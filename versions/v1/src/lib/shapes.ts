/**
 * Particle "shapes": every scene in the story is turned into the same number
 * of points so the GPU can morph any shape into any other.
 *
 * - Blender models (public/models/*.glb) are sampled on their surfaces.
 * - The rope knot and the terrain are generated procedurally here.
 *
 * Each point carries xyz + a "tag" (w) that marks the part it belongs to,
 * so the shader can highlight or animate parts (fingertips, wrench, camera…).
 */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshSurfaceSampler } from "three/addons/math/MeshSurfaceSampler.js";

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

export type Anchor = { center: THREE.Vector3; min: THREE.Vector3; max: THREE.Vector3 };

export type ShapeData = {
  id: string;
  points: Float32Array; // N * 4 (x, y, z, tag)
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
  tag?: (name: string) => number;
  skip?: RegExp; // parts left out of the particle cloud
};

const handTag = (n: string) => {
  if (/^(index|middle|ring|pinky|thumb)_j3$/.test(n)) return TAG.fingertip;
  if (n.startsWith("wrench")) return TAG.wrench;
  if (n.startsWith("imu")) return TAG.imu;
  if (n === "bolt_main") return TAG.bolt;
  if (/^(index|middle|ring|pinky|thumb|palm|thenar|forearm)/.test(n)) return TAG.hand;
  return TAG.none;
};
const workerTag = (n: string) => {
  if (n.startsWith("headcam")) return TAG.headcam;
  if (n.startsWith("imu_")) return TAG.workerImu;
  if (n.startsWith("gear") || n === "shaft" || n.startsWith("cover_bolt")) return TAG.workpiece;
  return TAG.none;
};

export const MODELS: ModelSpec[] = [
  { id: "arm", url: "/models/robot_arm.glb", size: 3.0, yaw: -0.55, dust: 0.08 },
  { id: "worker", url: "/models/worker_bench.glb", size: 2.6, yaw: -0.55, dust: 0.07, tag: workerTag },
  { id: "hand", url: "/models/hand_wrench.glb", size: 2.7, yaw: 0.55, pitch: 0.18, dust: 0.0, tag: handTag, skip: /^pipe/ },
  { id: "manufacturing", url: "/models/env_manufacturing.glb", size: 3.0, yaw: -0.5, dust: 0.08 },
  { id: "electronics", url: "/models/env_electronics.glb", size: 2.7, yaw: -0.45, pitch: 0.25, dust: 0.06 },
  { id: "logistics", url: "/models/env_logistics.glb", size: 2.9, yaw: -0.55, dust: 0.08 },
  { id: "retail", url: "/models/env_retail.glb", size: 2.9, yaw: -0.35, dust: 0.08 },
  { id: "hospitality", url: "/models/env_hospitality.glb", size: 2.6, yaw: -0.7, dust: 0.08 },
  { id: "agriculture", url: "/models/env_agriculture.glb", size: 3.0, yaw: -0.45, pitch: 0.12, dust: 0.05 },
];

/** Order of shapes in the GPU texture. */
export const SHAPE_IDS = ["knot", "terrain", ...MODELS.map((m) => m.id)] as const;
export type ShapeId = (typeof SHAPE_IDS)[number];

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

/** Fisher–Yates shuffle of 4-float records so morph pairings are random. */
function shuffle4(arr: Float32Array, rand: () => number) {
  const n = arr.length / 4;
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    for (let k = 0; k < 4; k++) {
      const t = arr[i * 4 + k];
      arr[i * 4 + k] = arr[j * 4 + k];
      arr[j * 4 + k] = t;
    }
  }
}

/** Centre, scale, rotate in place; returns the transform applied (for anchors). */
function normalise(arr: Float32Array, count: number, spec: { size: number; yaw: number; pitch?: number; lift?: number }) {
  const box = new THREE.Box3();
  const v = new THREE.Vector3();
  for (let i = 0; i < count; i++) box.expandByPoint(v.set(arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2]));
  const c = box.getCenter(new THREE.Vector3());
  const s = box.getSize(new THREE.Vector3());
  const k = spec.size / Math.max(s.x, s.y, s.z);
  const m = new THREE.Matrix4()
    .makeTranslation(0, spec.lift ?? 0, 0)
    .multiply(new THREE.Matrix4().makeRotationX(spec.pitch ?? 0))
    .multiply(new THREE.Matrix4().makeRotationY(spec.yaw))
    .multiply(new THREE.Matrix4().makeScale(k, k, k))
    .multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z));
  for (let i = 0; i < count; i++) {
    v.set(arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2]).applyMatrix4(m);
    arr[i * 4] = v.x; arr[i * 4 + 1] = v.y; arr[i * 4 + 2] = v.z;
  }
  return m;
}

/** A soft disc of dust on the floor under the object (DataCurve-style ground). */
function addDust(arr: Float32Array, from: number, to: number, rand: () => number, radius: number) {
  let minY = Infinity;
  for (let i = 0; i < from; i++) minY = Math.min(minY, arr[i * 4 + 1]);
  for (let i = from; i < to; i++) {
    const r = radius * Math.pow(rand(), 0.7);
    const a = rand() * Math.PI * 2;
    arr[i * 4] = Math.cos(a) * r;
    arr[i * 4 + 1] = minY - 0.02 + (rand() - 0.5) * 0.03;
    arr[i * 4 + 2] = Math.sin(a) * r * 0.75;
    arr[i * 4 + 3] = TAG.none;
  }
}

// ---------------------------------------------------------------- model sampling

async function sampleModel(spec: ModelSpec, N: number, loader: GLTFLoader): Promise<ShapeData> {
  const gltf = await loader.loadAsync(spec.url);
  gltf.scene.updateMatrixWorld(true);
  const parts: { name: string; geo: THREE.BufferGeometry; area: number }[] = [];
  gltf.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const geo = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
    const name = (mesh.name || mesh.parent?.name || "").replace(/_\d+$/, "").replace(/\.\d+$/, "");
    if (spec.skip?.test(name)) return;
    parts.push({ name, geo, area: triangleArea(geo) });
  });

  const rand = rng(spec.id.length * 9973 + N);
  const dustN = Math.floor(N * (spec.dust ?? 0));
  const surfN = N - dustN;
  // Allocate points ∝ area^0.78 so small details (bolts, fingers) stay legible.
  const weights = parts.map((p) => Math.pow(p.area, 0.78));
  const wsum = weights.reduce((a, b) => a + b, 0);
  const arr = new Float32Array(N * 4);
  const tagOf = spec.tag ?? (() => TAG.none);
  const ranges: { name: string; start: number; end: number }[] = [];

  let cursor = 0;
  const p = new THREE.Vector3();
  parts.forEach((part, pi) => {
    const n = pi === parts.length - 1 ? surfN - cursor : Math.round((surfN * weights[pi]) / wsum);
    if (n <= 0) return;
    const sampler = new MeshSurfaceSampler(new THREE.Mesh(part.geo)).build();
    const tag = tagOf(part.name);
    for (let i = 0; i < n && cursor < surfN; i++, cursor++) {
      sampler.sample(p);
      arr[cursor * 4] = p.x; arr[cursor * 4 + 1] = p.y; arr[cursor * 4 + 2] = p.z; arr[cursor * 4 + 3] = tag;
    }
    ranges.push({ name: part.name, start: cursor - n, end: cursor });
  });

  const matrix = normalise(arr, surfN, spec);
  addDust(arr, surfN, N, rand, spec.size * 0.75);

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
  shuffle4(arr, rand);
  parts.forEach((x) => x.geo.dispose());
  return { id: spec.id, points: arr, anchors, matrix };
}

// ---------------------------------------------------------------- procedural shapes

/** A three-strand rope tied as a trefoil knot. */
function makeKnot(N: number): ShapeData {
  const rand = rng(42);
  const arr = new Float32Array(N * 4);
  const curve = (t: number, out: THREE.Vector3) => {
    const a = t * Math.PI * 2;
    return out.set(Math.sin(a) + 2 * Math.sin(2 * a), Math.cos(a) - 2 * Math.cos(2 * a), -Math.sin(3 * a)).multiplyScalar(0.42);
  };
  const P = new THREE.Vector3(), P2 = new THREE.Vector3(), T = new THREE.Vector3(), Nn = new THREE.Vector3(), B = new THREE.Vector3();
  const up = new THREE.Vector3(0, 0, 1);
  const ropeR = 0.17, strandR = 0.085, twists = 34;
  const dust = Math.floor(N * 0.06);
  for (let i = 0; i < N - dust; i++) {
    const t = rand();
    curve(t, P); curve(t + 0.0005, P2);
    T.subVectors(P2, P).normalize();
    Nn.crossVectors(T, up).normalize();
    if (Nn.lengthSq() < 0.01) Nn.set(1, 0, 0);
    B.crossVectors(T, Nn).normalize();
    const strand = Math.floor(rand() * 3);
    const ph = t * Math.PI * 2 * twists + (strand * Math.PI * 2) / 3;
    const cx = Math.cos(ph) * (ropeR - strandR), cy = Math.sin(ph) * (ropeR - strandR);
    const sa = rand() * Math.PI * 2;
    const r = strandR * (0.92 + rand() * 0.08);
    const ox = cx + Math.cos(sa) * r, oy = cy + Math.sin(sa) * r;
    arr[i * 4] = P.x + Nn.x * ox + B.x * oy;
    arr[i * 4 + 1] = P.y + Nn.y * ox + B.y * oy;
    arr[i * 4 + 2] = P.z + Nn.z * ox + B.z * oy;
  }
  // loose fibres drifting off the rope
  for (let i = N - dust; i < N; i++) {
    curve(rand(), P);
    const d = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).multiplyScalar(1.4);
    arr[i * 4] = P.x + d.x; arr[i * 4 + 1] = P.y + d.y; arr[i * 4 + 2] = P.z + d.z;
  }
  shuffle4(arr, rand);
  return { id: "knot", points: arr, anchors: {} };
}

/** Rolling ground: "the real world" as an endless field of points. */
function makeTerrain(N: number): ShapeData {
  const rand = rng(7);
  const arr = new Float32Array(N * 4);
  const h = (x: number, z: number) =>
    0.55 * Math.sin(x * 0.55 + 1.3) * Math.cos(z * 0.7) +
    0.25 * Math.sin(x * 1.3 - z * 0.9) +
    0.12 * Math.sin(x * 3.1 + z * 2.3) +
    0.5 * Math.exp(-((x - 1.6) ** 2 + (z + 1.2) ** 2) * 0.35);
  for (let i = 0; i < N; i++) {
    const x = (rand() - 0.5) * 13;
    const z = (rand() - 0.5) * 9 - 1.0;
    const floating = rand() < 0.035;
    arr[i * 4] = x;
    arr[i * 4 + 1] = floating ? h(x, z) + rand() * 2.4 : h(x, z) + (rand() - 0.5) * 0.04;
    arr[i * 4 + 2] = z;
  }
  return { id: "terrain", points: arr, anchors: {} };
}

// ---------------------------------------------------------------- public

export async function buildShapes(N: number, onProgress?: (p: number) => void): Promise<ShapeData[]> {
  const loader = new GLTFLoader();
  const out: ShapeData[] = [makeKnot(N), makeTerrain(N)];
  let done = 2;
  const total = MODELS.length + 2;
  onProgress?.(done / total);
  const models = await Promise.all(
    MODELS.map(async (m) => {
      const s = await sampleModel(m, N, loader);
      onProgress?.(++done / total);
      return s;
    }),
  );
  return out.concat(models);
}
