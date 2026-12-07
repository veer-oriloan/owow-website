/**
 * Stage — the single WebGL canvas behind the page.
 * All shapes live in one float texture; the vertex shader reads shape A and
 * shape B for every particle and morphs between them (with a staggered,
 * turbulent transition). Everything is driven by `setFrame` from the director.
 */
import * as THREE from "three";
import { SHAPE_IDS, type ShapeData, type ShapeId } from "./shapes";

const TEX_W = 512;

export type CamPose = { pos: [number, number, number]; look: [number, number, number]; fov?: number };

export type Frame = {
  a: ShapeId;
  b: ShapeId;
  mix: number; // 0..1 morph from a to b
  camA: CamPose;
  camB: CamPose;
  spin: number; // extra yaw (radians) applied to the points object
  highlight: number; // tag id to highlight
  highlightAmt: number;
  depthTint: number;
  turn: number; // wrench turn angle (radians)
  pointScale: number;
  dim: number; // 0..1 global fade
};

const vert = /* glsl */ `
precision highp float;
precision highp sampler2D;
uniform sampler2D uPos;
uniform int uRows;
uniform float uA, uB, uMix, uTime, uSize, uPR, uScatter;
uniform float uHi, uHiAmt, uDepthTint, uDim;
uniform float uTurn, uTurnMaskA, uTurnMaskB;
uniform vec3 uTurnO, uTurnAx;
attribute float aIdx;
attribute vec4 aRnd;
varying float vAlpha;
varying vec3 vColor;

vec4 fetchP(float shape) {
  int i = int(aIdx);
  ivec2 c = ivec2(i % ${TEX_W}, i / ${TEX_W} + int(shape) * uRows);
  return texelFetch(uPos, c, 0);
}
vec3 rotAxis(vec3 v, vec3 k, float a) {
  float c = cos(a), s = sin(a);
  return v * c + cross(k, v) * s + k * dot(k, v) * (1.0 - c);
}
float isMoving(float tag) {
  // hand(1) fingertip(2) wrench(4) imu(5) turn together around the bolt
  return (abs(tag-1.0)<0.5 || abs(tag-2.0)<0.5 || abs(tag-4.0)<0.5 || abs(tag-5.0)<0.5) ? 1.0 : 0.0;
}

void main() {
  vec4 pa = fetchP(uA);
  vec4 pb = fetchP(uB);
  if (uTurnMaskA > 0.5 && isMoving(pa.w) > 0.5) pa.xyz = uTurnO + rotAxis(pa.xyz - uTurnO, uTurnAx, uTurn);
  if (uTurnMaskB > 0.5 && isMoving(pb.w) > 0.5) pb.xyz = uTurnO + rotAxis(pb.xyz - uTurnO, uTurnAx, uTurn);

  // staggered morph: each particle leaves at its own moment
  float t = clamp(uMix * 1.55 - aRnd.x * 0.55, 0.0, 1.0);
  t = t * t * (3.0 - 2.0 * t);
  vec3 p = mix(pa.xyz, pb.xyz, t);
  float tag = t < 0.5 ? pa.w : pb.w;

  // turbulence while in flight + a constant faint shimmer
  float fly = sin(3.14159 * t);
  vec3 n = vec3(
    sin(p.y * 1.7 + uTime * 0.6 + aRnd.y * 6.2831),
    sin(p.z * 1.9 + uTime * 0.5 + aRnd.z * 6.2831),
    sin(p.x * 1.5 + uTime * 0.7 + aRnd.w * 6.2831));
  p += n * (fly * 0.42 * uScatter + 0.006);
  p.y += fly * (aRnd.y - 0.5) * 0.5 * uScatter;

  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float depth = -mv.z;

  float hi = abs(tag - uHi) < 0.5 ? uHiAmt : 0.0;
  gl_PointSize = min(uSize * (0.45 + aRnd.y * 1.1) * (1.0 + hi * 1.3) / depth, 3.2 + hi * 2.0) * uPR;

  vec3 ink = vec3(0.925, 0.914, 0.890);
  vec3 acc = vec3(0.804, 0.949, 0.235);
  // depth-camera palette (near = signal yellow-green, far = cold blue)
  vec3 dcol = mix(vec3(0.85, 0.97, 0.35), vec3(0.16, 0.42, 0.78), smoothstep(4.6, 7.6, depth));
  vColor = mix(ink, dcol, uDepthTint);
  vColor = mix(vColor, acc, hi);
  vAlpha = (0.30 + 0.70 * aRnd.z) * smoothstep(16.0, 4.0, depth) * (1.0 - uDim) * (0.85 + hi * 0.6);
}
`;

const frag = /* glsl */ `
precision highp float;
varying float vAlpha;
varying vec3 vColor;
void main() {
  vec2 d = gl_PointCoord - 0.5;
  float r = dot(d, d);
  if (r > 0.25) discard;
  float a = smoothstep(0.25, 0.02, r);
  gl_FragColor = vec4(vColor * a * vAlpha, 1.0);
}
`;

export class Stage {
  renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(32, 1, 0.1, 60);
  points: THREE.Points;
  material: THREE.ShaderMaterial;
  shapes: Record<string, ShapeData> = {};
  private index: Record<string, number> = {};
  private pointer = new THREE.Vector2();
  private pointerEased = new THREE.Vector2();
  private look = new THREE.Vector3();
  private clock = new THREE.Clock();
  frame: Frame | null = null;
  reducedMotion = false;
  onTick: ((t: number) => void) | null = null;
  private raf = 0;

  constructor(canvas: HTMLCanvasElement, shapes: ShapeData[], N: number) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: "high-performance" });
    this.renderer.setClearColor(0x0b0c0e, 1);
    const pr = Math.min(window.devicePixelRatio, 2);
    this.renderer.setPixelRatio(pr);

    const rows = Math.ceil(N / TEX_W);
    const data = new Float32Array(TEX_W * rows * SHAPE_IDS.length * 4);
    SHAPE_IDS.forEach((id, k) => {
      const s = shapes.find((x) => x.id === id)!;
      this.shapes[id] = s;
      this.index[id] = k;
      data.set(s.points, k * rows * TEX_W * 4);
    });
    const tex = new THREE.DataTexture(data, TEX_W, rows * SHAPE_IDS.length, THREE.RGBAFormat, THREE.FloatType);
    tex.needsUpdate = true;

    const geo = new THREE.BufferGeometry();
    const idx = new Float32Array(N);
    const rnd = new Float32Array(N * 4);
    for (let i = 0; i < N; i++) {
      idx[i] = i;
      for (let k = 0; k < 4; k++) rnd[i * 4 + k] = Math.random();
    }
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    geo.setAttribute("aIdx", new THREE.BufferAttribute(idx, 1));
    geo.setAttribute("aRnd", new THREE.BufferAttribute(rnd, 4));
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 100);

    this.material = new THREE.ShaderMaterial({
      vertexShader: vert,
      fragmentShader: frag,
      transparent: true,
      depthWrite: false,
      depthTest: false,
      blending: THREE.AdditiveBlending,
      uniforms: {
        uPos: { value: tex },
        uRows: { value: rows },
        uA: { value: 0 }, uB: { value: 0 }, uMix: { value: 0 },
        uTime: { value: 0 },
        uSize: { value: 15 },
        uPR: { value: pr },
        uScatter: { value: 1 },
        uHi: { value: -1 }, uHiAmt: { value: 0 },
        uDepthTint: { value: 0 },
        uDim: { value: 0 },
        uTurn: { value: 0 }, uTurnMaskA: { value: 0 }, uTurnMaskB: { value: 0 },
        uTurnO: { value: new THREE.Vector3() },
        uTurnAx: { value: new THREE.Vector3(0, 0, 1) },
      },
    });
    this.points = new THREE.Points(geo, this.material);
    this.points.frustumCulled = false;
    this.scene.add(this.points);

    // wrench pivot: the main bolt. Its axis is Blender +Y, which glTF stores
    // as -Z; rotate it with the same transform baked into the hand shape.
    const hand = this.shapes["hand"];
    const bolt = hand?.anchors["bolt_main"];
    if (bolt && hand.matrix) {
      this.material.uniforms.uTurnO.value.copy(bolt.center);
      this.material.uniforms.uTurnAx.value.set(0, 0, -1).transformDirection(hand.matrix);
    }

    this.resize();
    window.addEventListener("resize", this.resize);
    window.addEventListener("pointermove", this.onPointer, { passive: true });
  }

  /** Small screen sizes get bigger points so the forms stay legible. */
  resize = () => {
    const w = window.innerWidth, h = window.innerHeight;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.material.uniforms.uSize.value = (w < 700 ? 17 : 15) * Math.min(1.25, Math.max(0.8, h / 900));
  };

  private onPointer = (e: PointerEvent) => {
    this.pointer.set((e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1);
  };

  setFrame(f: Frame) {
    this.frame = f;
  }

  start() {
    const loop = () => {
      this.raf = requestAnimationFrame(loop);
      this.tick();
    };
    loop();
  }

  private tick() {
    const t = this.clock.getElapsedTime();
    const f = this.frame;
    const u = this.material.uniforms;
    u.uTime.value = t;
    if (f) {
      u.uA.value = this.index[f.a];
      u.uB.value = this.index[f.b];
      u.uMix.value = f.mix;
      u.uScatter.value = this.reducedMotion ? 0 : 1;
      u.uHi.value = f.highlight;
      u.uHiAmt.value = f.highlightAmt;
      u.uDepthTint.value = f.depthTint;
      u.uTurn.value = f.turn;
      u.uTurnMaskA.value = f.a === "hand" ? 1 : 0;
      u.uTurnMaskB.value = f.b === "hand" ? 1 : 0;
      u.uDim.value = f.dim;

      // camera: eased between the two poses of the current transition
      const e = f.mix * f.mix * (3 - 2 * f.mix);
      const lerp = (a: number[], b: number[], i: number) => a[i] + (b[i] - a[i]) * e;
      this.pointerEased.lerp(this.pointer, 0.04);
      const px = this.reducedMotion ? 0 : this.pointerEased.x * 0.25;
      const py = this.reducedMotion ? 0 : this.pointerEased.y * 0.15;
      this.camera.position.set(lerp(f.camA.pos, f.camB.pos, 0) + px, lerp(f.camA.pos, f.camB.pos, 1) - py, lerp(f.camA.pos, f.camB.pos, 2));
      this.look.set(lerp(f.camA.look, f.camB.look, 0), lerp(f.camA.look, f.camB.look, 1), lerp(f.camA.look, f.camB.look, 2));
      this.camera.lookAt(this.look);
      const fov = (f.camA.fov ?? 32) + ((f.camB.fov ?? 32) - (f.camA.fov ?? 32)) * e;
      if (Math.abs(this.camera.fov - fov) > 1e-3) {
        this.camera.fov = fov;
        this.camera.updateProjectionMatrix();
      }
      this.points.rotation.y = f.spin + (this.reducedMotion ? 0 : Math.sin(t * 0.12) * 0.05);
    }
    this.points.updateMatrixWorld();
    this.camera.updateMatrixWorld();
    this.onTick?.(t);
    this.renderer.render(this.scene, this.camera);
  }

  /** Project a point in shape space (respecting the current spin) to CSS pixels. */
  project(local: THREE.Vector3, out = new THREE.Vector3()) {
    out.copy(local).applyMatrix4(this.points.matrixWorld).project(this.camera);
    return { x: (out.x * 0.5 + 0.5) * window.innerWidth, y: (-out.y * 0.5 + 0.5) * window.innerHeight, behind: out.z > 1 };
  }

  /** Apply the hand's wrench turn to a point (so overlays follow the animation). */
  turned(p: THREE.Vector3, angle: number, out = new THREE.Vector3()) {
    const o = this.material.uniforms.uTurnO.value as THREE.Vector3;
    const ax = this.material.uniforms.uTurnAx.value as THREE.Vector3;
    return out.copy(p).sub(o).applyAxisAngle(ax, angle).add(o);
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    window.removeEventListener("resize", this.resize);
    window.removeEventListener("pointermove", this.onPointer);
    this.points.geometry.dispose();
    this.material.dispose();
    this.renderer.dispose();
  }
}
