/**
 * Particle "shapes": every scene in the story is turned into the same number
 * of points so the GPU can morph any shape into any other.
 *
 * - Blender models (public/models/*.glb) are sampled on their surfaces, with
 *   crease-aware normals (for lighting) plus extra points laid along sharp
 *   feature edges (for a crisp, technical-drawing read).
 * - The rope knot and the terrain are generated procedurally here.
 *
 * Per point we produce two RGBA records:
 *   points: x, y, z, tag      (tag marks the part: fingertip, wrench, camera…)
 *   attrs:  nx, ny, nz, kind  (kind: 0 surface, 1 feature edge, 2 loose dust)
 *
 * This module runs inside a Web Worker (see shapes.worker.ts) so sampling
 * never blocks the page; `loadShapes` falls back to the main thread.
 */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshSurfaceSampler } from "three/addons/math/MeshSurfaceSampler.js";
import { toCreasedNormals } from "three/addons/utils/BufferGeometryUtils.js";

export const TAG = {
  none: 0,
  hand: 1, // hand + forearm (moves with the wrench)
  fingertip: 2,
  bolt: 3,
  wrench: 4,
  imu: 5,
  headcam: 6,
  workerImu: 7,
  workpiece: 8,
} as const;

export const KIND = { surface: 0, edge: 1, dust: 2, floor: 3 } as const;

export type Anchor = { center: THREE.Vector3; min: THREE.Vector3; max: THREE.Vector3 };

export type ShapeData = {
  id: string;
  points: Float32Array; // N * 4 (x, y, z, tag)
  attrs: Float32Array; // N * 4 (nx, ny, nz, kind)
  anchors: Record<string, Anchor>;
  /** model -> shape-space transform (for converting Blender axes) */
  matrix?: THREE.Matrix4;
};

type ModelSpec = {
  id: string;
  url: string;
  size: number; // longest dimension after normalising
  yaw: number; // radians, baked rotation for a good 3/4 view
  pitch?: number;
  lift?: number; // vertical offset after centring
  dust?: number; // share of points used for floor dust
  edges?: number; // share of points laid along feature edges
  tag?: (name: string) => number;
  skip?: RegExp; // parts left out of the particle cloud
};

const handTag = (n: string) => {
  if (/^(index|middle|ring|pinky|thumb)_(j3|tip|nail)/.test(n)) return TAG.fingertip;
  if (n.startsWith("wrench")) return TAG.wrench;
  if (n.startsWith("imu")) return TAG.imu;
  if (n.startsWith("bolt_main")) return TAG.bolt;
  if (/^(index|middle|ring|pinky|thumb|palm|thenar|forearm|glove|hand)/.test(n)) return TAG.hand;
  return TAG.none;
};
const workerTag = (n: string) => {
  if (n.startsWith("headcam")) return TAG.headcam;
  if (n.startsWith("imu_")) return TAG.workerImu;
  if (n.startsWith("gear") || n.startsWith("shaft") || n.startsWith("cover_bolt")) return TAG.workpiece;
  return TAG.none;
};

export const MODELS: ModelSpec[] = [
  { id: "arm", url: "/models/robot_arm.glb", size: 3.0, yaw: -0.55, dust: 0.07, edges: 0.14 },
  { id: "worker", url: "/models/worker_bench.glb", size: 2.6, yaw: -0.95, dust: 0.06, edges: 0.11, tag: workerTag },
  { id: "hand", url: "/models/hand_wrench.glb", size: 2.9, yaw: 0.55, pitch: 0.18, dust: 0.0, edges: 0.11, tag: handTag, skip: /^pipe/ },
  { id: "manufacturing", url: "/models/env_manufacturing.glb", size: 3.6, yaw: -0.5, dust: 0.07, edges: 0.14 },
  { id: "electronics", url: "/models/env_electronics.glb", size: 3.1, yaw: -0.45, pitch: 0.25, dust: 0.05, edges: 0.15 },
  { id: "logistics", url: "/models/env_logistics.glb", size: 3.4, yaw: -0.55, dust: 0.07, edges: 0.15 },
  { id: "retail", url: "/models/env_retail.glb", size: 3.3, yaw: -0.35, dust: 0.07, edges: 0.14 },
  { id: "hospitality", url: "/models/env_hospitality.glb", size: 3.0, yaw: -0.7, dust: 0.07, edges: 0.11 },
  { id: "agriculture", url: "/models/env_agriculture.glb", size: 3.4, yaw: -0.5, pitch: 0.1, dust: 0.04, edges: 0.14 },
];

/** Order of shapes in the GPU texture. */
export const SHAPE_IDS = ["knot", "terrain", ...MODELS.map((m) => m.id)] as const;
export type ShapeId = (typeof SHAPE_IDS)[number];

const CREASE = THREE.MathUtils.degToRad(34);

// ---------------------------------------------------------------- helpers

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function triangleArea(geo: THREE.BufferGeometry) {
  const pos = geo.attributes.position;
  const idx = geo.index;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const count = idx ? idx.count : pos.count;
  let area = 0;
  for (let i = 0; i < count; i += 3) {
    const ia = idx ? idx.getX(i) : i, ib = idx ? idx.getX(i + 1) : i + 1, ic = idx ? idx.getX(i + 2) : i + 2;
    a.fromBufferAttribute(pos, ia); b.fromBufferAttribute(pos, ib); c.fromBufferAttribute(pos, ic);
    area += b.sub(a).cross(c.sub(a)).length() * 0.5;
  }
  return area;
}

/** Fisher–Yates shuffle of paired 4-float records so morph pairings are random. */
function shuffle(a: Float32Array, b: Float32Array, rand: () => number) {
  const n = a.length / 4;
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    for (let k = 0; k < 4; k++) {
      let t = a[i * 4 + k]; a[i * 4 + k] = a[j * 4 + k]; a[j * 4 + k] = t;
      t = b[i * 4 + k]; b[i * 4 + k] = b[j * 4 + k]; b[j * 4 + k] = t;
    }
  }
}

/** Centre, scale, rotate in place; returns the transform applied (for anchors). */
function normalise(arr: Float32Array, nrm: Float32Array, count: number, spec: { size: number; yaw: number; pitch?: number; lift?: number }) {
  const box = new THREE.Box3();
  const v = new THREE.Vector3();
  for (let i = 0; i < count; i++) box.expandByPoint(v.set(arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2]));
  const c = box.getCenter(new THREE.Vector3());
  const s = box.getSize(new THREE.Vector3());
  const k = spec.size / Math.max(s.x, s.y, s.z);
  const rot = new THREE.Matrix4().makeRotationX(spec.pitch ?? 0).multiply(new THREE.Matrix4().makeRotationY(spec.yaw));
  const m = new THREE.Matrix4()
    .makeTranslation(0, spec.lift ?? 0, 0)
    .multiply(rot)
    .multiply(new THREE.Matrix4().makeScale(k, k, k))
    .multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z));
  for (let i = 0; i < count; i++) {
    v.set(arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2]).applyMatrix4(m);
    arr[i * 4] = v.x; arr[i * 4 + 1] = v.y; arr[i * 4 + 2] = v.z;
    v.set(nrm[i * 4], nrm[i * 4 + 1], nrm[i * 4 + 2]);
    if (v.lengthSq() > 0) {
      v.applyMatrix4(rot).normalize();
      nrm[i * 4] = v.x; nrm[i * 4 + 1] = v.y; nrm[i * 4 + 2] = v.z;
    }
  }
  return m;
}

/** A soft disc of dust on the floor under the object (DataCurve-style ground). */
function addDust(arr: Float32Array, nrm: Float32Array, from: number, to: number, rand: () => number, radius: number) {
  let minY = Infinity;
  for (let i = 0; i < from; i++) minY = Math.min(minY, arr[i * 4 + 1]);
  for (let i = from; i < to; i++) {
    const r = radius * Math.pow(rand(), 0.7);
    const a = rand() * Math.PI * 2;
    arr[i * 4] = Math.cos(a) * r;
    arr[i * 4 + 1] = minY - 0.02 + (rand() - 0.5) * 0.025;
    arr[i * 4 + 2] = Math.sin(a) * r * 0.75;
    arr[i * 4 + 3] = TAG.none;
    // floor points face up so they catch the key light
    nrm[i * 4] = 0; nrm[i * 4 + 1] = 1; nrm[i * 4 + 2] = 0; nrm[i * 4 + 3] = KIND.floor;
  }
}

/** Sharp feature edges of a geometry, as a flat list of segment endpoints. */
function featureEdges(geo: THREE.BufferGeometry) {
  const eg = new THREE.EdgesGeometry(geo, 25);
  const pos = eg.attributes.position.array as Float32Array;
  let length = 0;
  const lens = new Float32Array(pos.length / 6);
  for (let i = 0; i < lens.length; i++) {
    const o = i * 6;
    const l = Math.hypot(pos[o + 3] - pos[o], pos[o + 4] - pos[o + 1], pos[o + 5] - pos[o + 2]);
    lens[i] = l;
    length += l;
  }
  // cumulative distribution for length-weighted sampling
  const cdf = new Float32Array(lens.length);
  let acc = 0;
  for (let i = 0; i < lens.length; i++) { acc += lens[i]; cdf[i] = acc; }
  eg.dispose();
  return { pos, cdf, length };
}

function pickSegment(cdf: Float32Array, x: number) {
  let lo = 0, hi = cdf.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (cdf[mid] < x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

// ---------------------------------------------------------------- model sampling

async function sampleModel(spec: ModelSpec, N: number, loader: GLTFLoader, base: string): Promise<ShapeData> {
  const gltf = await loader.loadAsync(base + spec.url);
  gltf.scene.updateMatrixWorld(true);
  type Part = { name: string; geo: THREE.BufferGeometry; area: number; edges: ReturnType<typeof featureEdges> };
  const parts: Part[] = [];
  gltf.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const name = (mesh.name || mesh.parent?.name || "").replace(/_\d+$/, "").replace(/\.\d+$/, "");
    if (spec.skip?.test(name)) return;
    const world = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
    world.deleteAttribute("normal");
    const geo = toCreasedNormals(world, CREASE);
    parts.push({ name, geo, area: triangleArea(geo), edges: featureEdges(world) });
    world.dispose();
  });

  const rand = rng(spec.id.length * 9973 + N);
  const dustN = Math.floor(N * (spec.dust ?? 0));
  const edgeN = Math.floor(N * (spec.edges ?? 0));
  const surfN = N - dustN - edgeN;
  const bodyN = surfN + edgeN; // everything that belongs to the object
  // Allocate points ∝ area^0.78 so small details (bolts, fingers) stay legible.
  const weights = parts.map((p) => Math.pow(p.area, 0.78));
  const wsum = weights.reduce((a, b) => a + b, 0);
  const eweights = parts.map((p) => Math.pow(p.edges.length, 0.85));
  const esum = eweights.reduce((a, b) => a + b, 0) || 1;
  const arr = new Float32Array(N * 4);
  const nrm = new Float32Array(N * 4);
  const tagOf = spec.tag ?? (() => TAG.none);
  const ranges: { name: string; start: number; end: number }[] = [];

  let cursor = 0;
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  let edgeLeft = edgeN;
  parts.forEach((part, pi) => {
    const last = pi === parts.length - 1;
    const ns = last ? surfN - (cursor - (edgeN - edgeLeft)) : Math.round((surfN * weights[pi]) / wsum);
    const ne = last ? edgeLeft : Math.min(edgeLeft, Math.round((edgeN * eweights[pi]) / esum));
    const start = cursor;
    const tag = tagOf(part.name);
    if (ns > 0) {
      const sampler = new MeshSurfaceSampler(new THREE.Mesh(part.geo)).build();
      for (let i = 0; i < ns && cursor < bodyN; i++, cursor++) {
        sampler.sample(p, n);
        arr.set([p.x, p.y, p.z, tag], cursor * 4);
        nrm.set([n.x, n.y, n.z, KIND.surface], cursor * 4);
      }
    }
    const E = part.edges;
    if (ne > 0 && E.length > 0) {
      for (let i = 0; i < ne && cursor < bodyN; i++, cursor++) {
        const s = pickSegment(E.cdf, rand() * E.length) * 6;
        const t = rand();
        arr.set([
          E.pos[s] + (E.pos[s + 3] - E.pos[s]) * t,
          E.pos[s + 1] + (E.pos[s + 4] - E.pos[s + 1]) * t,
          E.pos[s + 2] + (E.pos[s + 5] - E.pos[s + 2]) * t,
          tag,
        ], cursor * 4);
        nrm.set([0, 0, 0, KIND.edge], cursor * 4);
      }
      edgeLeft -= ne;
    }
    if (cursor > start) ranges.push({ name: part.name, start, end: cursor });
  });
  // any rounding remainder becomes surface points on the largest part
  if (cursor < bodyN) {
    const big = parts.reduce((a, b) => (b.area > a.area ? b : a));
    const sampler = new MeshSurfaceSampler(new THREE.Mesh(big.geo)).build();
    const tag = tagOf(big.name);
    for (; cursor < bodyN; cursor++) {
      sampler.sample(p, n);
      arr.set([p.x, p.y, p.z, tag], cursor * 4);
      nrm.set([n.x, n.y, n.z, KIND.surface], cursor * 4);
    }
  }

  const matrix = normalise(arr, nrm, bodyN, spec);
  addDust(arr, nrm, bodyN, N, rand, spec.size * 0.75);

  // anchors (centre + bounds of each named part) — computed before shuffling
  const anchors: Record<string, Anchor> = {};
  for (const r of ranges) {
    const a = anchors[r.name] ?? { center: new THREE.Vector3(), min: new THREE.Vector3(Infinity, Infinity, Infinity), max: new THREE.Vector3(-Infinity, -Infinity, -Infinity) };
    const sum = new THREE.Vector3();
    for (let i = r.start; i < r.end; i++) {
      p.set(arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2]);
      sum.add(p); a.min.min(p); a.max.max(p);
    }
    a.center.copy(sum.divideScalar(Math.max(1, r.end - r.start)));
    anchors[r.name] = a;
  }
  shuffle(arr, nrm, rand);
  parts.forEach((x) => x.geo.dispose());
  return { id: spec.id, points: arr, attrs: nrm, anchors, matrix };
}

// ---------------------------------------------------------------- procedural shapes

/** A three-strand rope tied as a trefoil knot, with fibre texture. */
function makeKnot(N: number): ShapeData {
  const rand = rng(42);
  const arr = new Float32Array(N * 4);
  const nrm = new Float32Array(N * 4);
  const curve = (t: number, out: THREE.Vector3) => {
    const a = t * Math.PI * 2;
    return out.set(Math.sin(a) + 2 * Math.sin(2 * a), Math.cos(a) - 2 * Math.cos(2 * a), -Math.sin(3 * a)).multiplyScalar(0.42);
  };
  const P = new THREE.Vector3(), P2 = new THREE.Vector3(), T = new THREE.Vector3(), Nn = new THREE.Vector3(), B = new THREE.Vector3();
  const up = new THREE.Vector3(0, 0, 1);
  const ropeR = 0.17, strandR = 0.085, twists = 34;
  const dust = Math.floor(N * 0.05);
  const seams = Math.floor(N * 0.14); // bright grooves between strands
  for (let i = 0; i < N - dust; i++) {
    const t = rand();
    curve(t, P); curve(t + 0.0005, P2);
    T.subVectors(P2, P).normalize();
    Nn.crossVectors(T, up).normalize();
    if (Nn.lengthSq() < 0.01) Nn.set(1, 0, 0);
    B.crossVectors(T, Nn).normalize();
    const strand = Math.floor(rand() * 3);
    const ph = t * Math.PI * 2 * twists + (strand * Math.PI * 2) / 3;
    let ox: number, oy: number, nx: number, ny: number, kind: number = KIND.surface;
    if (i < seams) {
      // groove line where two strands meet, on the rope's outer surface
      const g = ph + Math.PI / 3;
      ox = Math.cos(g) * ropeR * 0.86; oy = Math.sin(g) * ropeR * 0.86;
      nx = Math.cos(g); ny = Math.sin(g); kind = KIND.edge;
    } else {
      const cx = Math.cos(ph) * (ropeR - strandR), cy = Math.sin(ph) * (ropeR - strandR);
      // fibre twist: points bunch along a helix on each strand
      const fib = Math.floor(rand() * 7);
      const sa = rand() < 0.5 ? rand() * Math.PI * 2 : ph * 1.6 + (fib * Math.PI * 2) / 7 + (rand() - 0.5) * 0.3;
      const r = strandR * (0.93 + rand() * 0.07);
      ox = cx + Math.cos(sa) * r; oy = cy + Math.sin(sa) * r;
      nx = Math.cos(sa); ny = Math.sin(sa);
    }
    arr[i * 4] = P.x + Nn.x * ox + B.x * oy;
    arr[i * 4 + 1] = P.y + Nn.y * ox + B.y * oy;
    arr[i * 4 + 2] = P.z + Nn.z * ox + B.z * oy;
    nrm[i * 4] = Nn.x * nx + B.x * ny;
    nrm[i * 4 + 1] = Nn.y * nx + B.y * ny;
    nrm[i * 4 + 2] = Nn.z * nx + B.z * ny;
    nrm[i * 4 + 3] = kind;
  }
  // loose fibres drifting off the rope
  for (let i = N - dust; i < N; i++) {
    curve(rand(), P);
    const d = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).multiplyScalar(1.4);
    arr[i * 4] = P.x + d.x; arr[i * 4 + 1] = P.y + d.y; arr[i * 4 + 2] = P.z + d.z;
    nrm[i * 4 + 3] = KIND.dust;
  }
  shuffle(arr, nrm, rand);
  return { id: "knot", points: arr, attrs: nrm, anchors: {} };
}

/** Rolling ground: "the real world" as an endless field of points, with contour lines. */
function makeTerrain(N: number): ShapeData {
  const rand = rng(7);
  const arr = new Float32Array(N * 4);
  const nrm = new Float32Array(N * 4);
  const h = (x: number, z: number) =>
    0.55 * Math.sin(x * 0.55 + 1.3) * Math.cos(z * 0.7) +
    0.25 * Math.sin(x * 1.3 - z * 0.9) +
    0.12 * Math.sin(x * 3.1 + z * 2.3) +
    0.05 * Math.sin(x * 7.3 - z * 5.1) +
    0.5 * Math.exp(-((x - 1.6) ** 2 + (z + 1.2) ** 2) * 0.35);
  const e = 0.01;
  for (let i = 0; i < N; i++) {
    let x = (rand() - 0.5) * 13;
    let z = (rand() - 0.5) * 9 - 1.0;
    let kind: number = KIND.surface;
    const roll = rand();
    if (roll < 0.035) kind = KIND.dust;
    else if (roll < 0.2) {
      // contour lines: snap the point onto an iso-height (a survey map in 3D)
      kind = KIND.edge;
      for (let k = 0; k < 6; k++) {
        const y = h(x, z);
        const target = Math.round(y / 0.16) * 0.16;
        const gx = (h(x + e, z) - h(x - e, z)) / (2 * e), gz = (h(x, z + e) - h(x, z - e)) / (2 * e);
        const g2 = gx * gx + gz * gz + 1e-4;
        x -= ((y - target) * gx) / g2;
        z -= ((y - target) * gz) / g2;
      }
    }
    const y = h(x, z);
    const gx = (h(x + e, z) - h(x - e, z)) / (2 * e), gz = (h(x, z + e) - h(x, z - e)) / (2 * e);
    const nl = Math.hypot(gx, 1, gz);
    arr[i * 4] = x;
    arr[i * 4 + 1] = kind === KIND.dust ? y + rand() * 2.4 : y + (kind === KIND.edge ? 0.004 : (rand() - 0.5) * 0.03);
    arr[i * 4 + 2] = z;
    nrm[i * 4] = kind === KIND.dust ? 0 : -gx / nl;
    nrm[i * 4 + 1] = kind === KIND.dust ? 0 : 1 / nl;
    nrm[i * 4 + 2] = kind === KIND.dust ? 0 : -gz / nl;
    nrm[i * 4 + 3] = kind;
  }
  return { id: "terrain", points: arr, attrs: nrm, anchors: {} };
}

// ---------------------------------------------------------------- build (runs in the worker)

export async function buildShapes(N: number, onProgress?: (p: number) => void, base = ""): Promise<ShapeData[]> {
  const loader = new GLTFLoader();
  const out: ShapeData[] = [makeKnot(N), makeTerrain(N)];
  let done = 2;
  const total = MODELS.length + 2;
  onProgress?.(done / total);
  const models = await Promise.all(
    MODELS.map(async (m) => {
      const s = await sampleModel(m, N, loader, base);
      onProgress?.(++done / total);
      return s;
    }),
  );
  return out.concat(models);
}

// ---------------------------------------------------------------- transfer helpers

type V3 = [number, number, number];
export type WireShape = {
  id: string;
  points: Float32Array;
  attrs: Float32Array;
  anchors: Record<string, { c: V3; min: V3; max: V3 }>;
  matrix?: number[];
};

export function toWire(s: ShapeData): WireShape {
  const anchors: WireShape["anchors"] = {};
  for (const [k, a] of Object.entries(s.anchors)) anchors[k] = { c: a.center.toArray() as V3, min: a.min.toArray() as V3, max: a.max.toArray() as V3 };
  return { id: s.id, points: s.points, attrs: s.attrs, anchors, matrix: s.matrix?.toArray() };
}

export function fromWire(w: WireShape): ShapeData {
  const anchors: Record<string, Anchor> = {};
  for (const [k, a] of Object.entries(w.anchors))
    anchors[k] = { center: new THREE.Vector3(...a.c), min: new THREE.Vector3(...a.min), max: new THREE.Vector3(...a.max) };
  return { id: w.id, points: w.points, attrs: w.attrs, anchors, matrix: w.matrix ? new THREE.Matrix4().fromArray(w.matrix) : undefined };
}
