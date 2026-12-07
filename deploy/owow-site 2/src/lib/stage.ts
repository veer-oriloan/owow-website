/**
 * Stage — the single WebGL canvas behind the page.
 *
 * All shapes live in two float textures (position+tag, normal+kind). The vertex
 * shader reads shape A and shape B for every particle and either morphs them in
 * place or "flies" from one to the other. Particles are lit like a surface
 * (key / fill / rim light from their normals, back faces dimmed), feature
 * edges render as fine bright lines, and a depth-of-field term softens points
 * away from the focal plane. A second, world-space layer of floating motes
 * gives the space around the models real depth.
 *
 * Everything is driven by `setFrame` from the director.
 */
import * as THREE from "three";
import { SHAPE_IDS, type ShapeData, type ShapeId } from "./shapes";

const TEX_W = 512;
/** aspect ratio the desktop camera framings were authored at (16:10) */
const REF_ASPECT = 1.6;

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
uniform sampler2D uAttr;
uniform int uRows;
uniform float uA, uB, uMix, uTime, uSize, uPR, uScatter, uDensity;
uniform float uHi, uHiAmt, uDepthTint, uDim;
uniform float uTurn, uTurnMaskA, uTurnMaskB;
uniform vec3 uTurnO, uTurnAx;
uniform float uTravel, uDist, uRadius;
uniform vec3 uDir;
uniform float uFocus, uAperture;
attribute float aIdx;
attribute vec4 aRnd;
varying float vAlpha;
varying vec3 vColor;
varying float vSoft;

ivec2 cell(float shape) {
  int i = int(aIdx);
  return ivec2(i % ${TEX_W}, i / ${TEX_W} + int(shape) * uRows);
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
  vec4 pa = texelFetch(uPos, cell(uA), 0);
  vec4 pb = texelFetch(uPos, cell(uB), 0);
  vec4 na = texelFetch(uAttr, cell(uA), 0);
  vec4 nb = texelFetch(uAttr, cell(uB), 0);
  if (uTurnMaskA > 0.5 && isMoving(pa.w) > 0.5) {
    pa.xyz = uTurnO + rotAxis(pa.xyz - uTurnO, uTurnAx, uTurn);
    na.xyz = rotAxis(na.xyz, uTurnAx, uTurn);
  }
  if (uTurnMaskB > 0.5 && isMoving(pb.w) > 0.5) {
    pb.xyz = uTurnO + rotAxis(pb.xyz - uTurnO, uTurnAx, uTurn);
    nb.xyz = rotAxis(nb.xyz, uTurnAx, uTurn);
  }

  vec3 p;
  float tag;
  vec4 nk;          // normal + kind of whichever shape this particle shows
  float fly;
  float travelFade = 1.0;
  float streak = 0.0;

  if (uTravel > 0.5) {
    // ---- travel: shape A streams toward (and past) the viewer, shape B
    // arrives out of the depth behind it — a flight from model to model.
    // Front of A leaves first; back of B lands first, so it reads as depth.
    float kA = clamp(aRnd.x * 0.72 + (0.5 - dot(pa.xyz, uDir) / (2.0 * uRadius)) * 0.28, 0.0, 1.0);
    float kB = clamp(aRnd.x * 0.72 + (0.5 + dot(pb.xyz, uDir) / (2.0 * uRadius)) * 0.28, 0.0, 1.0);
    float oS = kA * 0.36;
    float oE = oS + 0.30;
    float iS = max(0.34 + kB * 0.36, oE);
    float iD = max(0.06, min(0.30, 1.0 - iS));
    float o = clamp((uMix - oS) / (oE - oS), 0.0, 1.0);
    float ii = clamp((uMix - iS) / iD, 0.0, 1.0);
    if (o < 1.0) {
      float k = o * o * o;                       // accelerate away from the form
      p = pa.xyz + uDir * k * uDist;
      p = rotAxis(p, uDir, k * 0.9 * (aRnd.w - 0.5));  // slight vortex
      tag = pa.w; nk = na;
      fly = sin(3.14159 * min(o * 2.0, 1.0)) * (1.0 - o);
      streak = k;
    } else {
      float k = 1.0 - ii;
      k = k * k * k;                             // decelerate into place
      p = pb.xyz - uDir * k * uDist * 1.15;
      p = rotAxis(p, uDir, -k * 0.9 * (aRnd.w - 0.5));
      tag = pb.w; nk = nb;
      fly = sin(3.14159 * max(ii, 0.5)) * k;
      streak = k * 0.6;
      travelFade = smoothstep(0.0, 0.2, ii);
    }
  } else {
    // ---- in-place morph (same scene, different state)
    float t = clamp(uMix * 1.55 - aRnd.x * 0.55, 0.0, 1.0);
    t = t * t * (3.0 - 2.0 * t);
    p = mix(pa.xyz, pb.xyz, t);
    bool useA = t < 0.5;
    tag = useA ? pa.w : pb.w;
    nk = useA ? na : nb;
    fly = sin(3.14159 * t);
  }
  float kind = nk.w;
  bool isEdge = kind > 0.5 && kind < 1.5;
  bool isDust = kind > 1.5 && kind < 2.5;
  bool isFloor = kind > 2.5;

  // turbulence while in flight + a constant faint shimmer (edges hold still)
  vec3 n = vec3(
    sin(p.y * 1.7 + uTime * 0.6 + aRnd.y * 6.2831),
    sin(p.z * 1.9 + uTime * 0.5 + aRnd.z * 6.2831),
    sin(p.x * 1.5 + uTime * 0.7 + aRnd.w * 6.2831));
  float sc = uTravel > 0.5 ? 0.16 : 0.42;
  p += n * (fly * sc * uScatter + (isEdge ? 0.0015 : isDust ? 0.02 : 0.004));
  p.y += fly * (aRnd.y - 0.5) * sc * 1.2 * uScatter;

  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float depth = max(-mv.z, 0.05);

  // ---------------------------------------------------------------- lighting
  float lit = 1.0;
  vec3 tint = vec3(1.0);
  if (!isEdge && !isDust && !isFloor && dot(nk.xyz, nk.xyz) > 0.25) {
    vec3 nv = normalize(normalMatrix * nk.xyz);
    vec3 vd = normalize(-mv.xyz);
    float facing = dot(nv, vd);
    vec3 L1 = normalize(vec3(-0.55, 0.75, 0.45));   // warm key, upper left
    vec3 L2 = normalize(vec3(0.8, -0.05, 0.35));    // cool fill, right
    float key = max(dot(nv, L1), 0.0);
    float fill = max(dot(nv, L2), 0.0);
    float rim = pow(1.0 - clamp(abs(facing), 0.0, 1.0), 2.6);
    float spec = pow(max(dot(reflect(-L1, nv), vd), 0.0), 18.0);
    lit = 0.18 + key * 1.45 + fill * 0.4 + rim * 0.7 + spec * 0.9;
    // surfaces turned away from the viewer sit "behind" the object: dim them
    lit *= mix(0.3, 1.0, smoothstep(-0.3, 0.25, facing));
    tint = mix(vec3(0.78, 0.86, 1.0), vec3(1.0, 0.95, 0.88), clamp(key * 1.2 - fill * 0.4 + 0.3, 0.0, 1.0));
  } else if (isEdge) {
    lit = 1.45;
  } else if (isFloor) {
    lit = 0.42;
  } else {
    lit = 0.7;
  }
  // in flight, the light matters less than the motion
  lit = mix(lit, 1.0, clamp(streak * 1.5, 0.0, 1.0));

  // ---------------------------------------------------------------- size + depth of field
  float hi = abs(tag - uHi) < 0.5 ? uHiAmt : 0.0;
  float baseSize = uSize * (0.45 + aRnd.y * 1.1) * (isEdge ? 0.72 : 1.0) * (1.0 + hi * 1.3) / depth;
  float cap = 3.0 + hi * 2.0 + streak * 3.5;
  float sz = min(baseSize, cap);
  float coc = clamp(abs(depth - uFocus) / uFocus * uAperture, 0.0, 6.0);
  float total = sz + coc;
  gl_PointSize = total * uPR;
  // energy-conserving blur: a bigger disc gets dimmer
  float blurDim = (sz * sz) / (total * total);
  vSoft = coc / total;

  // ---------------------------------------------------------------- colour
  vec3 ink = vec3(0.945, 0.935, 0.910) * tint;
  vec3 acc = vec3(0.804, 0.949, 0.235);
  vec3 dcol = mix(vec3(0.85, 0.97, 0.35), vec3(0.20, 0.48, 0.86), smoothstep(4.6, 7.6, depth));
  vColor = mix(ink, dcol, uDepthTint) * lit;
  vColor = mix(vColor, acc * 1.15, hi);
  vColor = mix(vColor, acc, streak * smoothstep(5.0, 1.5, depth) * 0.45);
  float nearFade = smoothstep(0.6, 2.2, depth);
  float base = isEdge ? 0.62 : (0.30 + 0.62 * aRnd.z);
  vAlpha = base * uDensity * smoothstep(18.0, 4.0, depth) * nearFade * travelFade * blurDim
         * (1.0 - uDim) * (0.85 + hi * 0.6);
}
`;

const frag = /* glsl */ `
precision highp float;
varying float vAlpha;
varying vec3 vColor;
varying float vSoft;
void main() {
  vec2 d = gl_PointCoord - 0.5;
  float r = dot(d, d);
  if (r > 0.25) discard;
  // sharp points are bright cores; defocused points become flat soft discs
  float sharp = exp(-r * 16.0);
  float disc = smoothstep(0.25, 0.16, r) * 0.9 + exp(-r * 6.0) * 0.1;
  float a = mix(sharp, disc, clamp(vSoft * 1.4, 0.0, 1.0));
  gl_FragColor = vec4(vColor * a * vAlpha, 1.0);
}
`;

/* floating motes: world-space dust around the whole scene, heavily defocused */
const moteVert = /* glsl */ `
precision highp float;
uniform float uTime, uPR, uFocus, uDim, uSpeed;
attribute vec4 aRnd;
varying float vAlpha;
varying float vSoft;
void main() {
  vec3 p = position;
  // slow drift; wrap inside a 24 x 12 x 24 volume
  p.x += sin(uTime * 0.05 + aRnd.x * 6.28) * 0.6;
  p.y += mod(uTime * (0.03 + aRnd.y * 0.05) + aRnd.z * 12.0, 12.0) - 6.0;
  p.z += cos(uTime * 0.04 + aRnd.w * 6.28) * 0.6;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float depth = max(-mv.z, 0.05);
  float sz = (0.8 + aRnd.w * 1.6) * 8.0 / depth;
  float coc = clamp(abs(depth - uFocus) / uFocus * 9.0, 0.0, 22.0);
  float total = min(sz + coc, 34.0);
  gl_PointSize = total * uPR;
  vSoft = coc / max(total, 0.001);
  vAlpha = (0.2 + 0.5 * aRnd.x) * (sz * sz) / (total * total) * 9.0 * smoothstep(0.3, 1.2, depth)
         * smoothstep(26.0, 8.0, depth) * (1.0 - uDim * 0.6) * (1.0 + uSpeed * 1.5);
  vAlpha = min(vAlpha, 0.55);
}
`;
const moteFrag = /* glsl */ `
precision highp float;
varying float vAlpha;
varying float vSoft;
void main() {
  vec2 d = gl_PointCoord - 0.5;
  float r = dot(d, d);
  if (r > 0.25) discard;
  float sharp = exp(-r * 18.0);
  float disc = smoothstep(0.25, 0.19, r) * 0.75 + exp(-r * 8.0) * 0.25;
  float a = mix(sharp, disc, clamp(vSoft * 1.3, 0.0, 1.0));
  gl_FragColor = vec4(vec3(0.95, 0.93, 0.88) * a * vAlpha, 1.0);
}
`;

/* full-screen atmosphere: charcoal base, a warm dusk glow up top, cool haze low,
   soft vignette and fine grain — dark, but never flat black. */
const bgVert = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;
const bgFrag = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform float uTime, uAspect, uDim, uTravel;
uniform vec2 uParallax;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 uv = vUv;
  vec2 q = vec2((uv.x - 0.5) * uAspect, uv.y - 0.5);
  vec3 base = vec3(0.090, 0.094, 0.106);           // #17181b
  // warm dusk glow (upper right), drifting slightly with the pointer
  vec2 g1 = q - vec2(0.38 * uAspect, 0.42) - uParallax * 0.04;
  float w = exp(-dot(g1, g1) * 1.6);
  // cool haze along the floor
  vec2 g2 = q - vec2(-0.25 * uAspect, -0.62) + uParallax * 0.03;
  float c = exp(-dot(g2, g2) * 2.2);
  // central lift behind the models
  float m = exp(-dot(q, q) * 1.4);
  vec3 col = base;
  col += vec3(0.135, 0.112, 0.092) * w;            // warm, like late light on concrete
  col += vec3(0.040, 0.058, 0.080) * c;            // cold blue haze
  col += vec3(0.030, 0.031, 0.034) * m;
  col += vec3(0.020, 0.030, 0.010) * m * uTravel;  // faint signal bloom in flight
  float vig = smoothstep(1.25, 0.25, length(q * vec2(0.85, 1.0)));
  col *= mix(0.72, 1.0, vig);
  col *= 1.0 - uDim * 0.12;
  col += (hash(uv * 900.0 + fract(uTime) * 37.0) - 0.5) * 0.018; // grain
  gl_FragColor = vec4(col, 1.0);
}
`;

export class Stage {
  renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(32, 1, 0.1, 60);
  points: THREE.Points;
  material: THREE.ShaderMaterial;
  motes: THREE.Points;
  moteMat: THREE.ShaderMaterial;
  bg: THREE.ShaderMaterial;
  shapes: Record<string, ShapeData> = {};
  private bgScene = new THREE.Scene();
  private bgCam = new THREE.Camera();
  private dirW = new THREE.Vector3();
  private tmp = new THREE.Vector3();
  private qInv = new THREE.Quaternion();
  private index: Record<string, number> = {};
  private pointer = new THREE.Vector2();
  private pointerEased = new THREE.Vector2();
  private look = new THREE.Vector3();
  private t0 = performance.now();
  private N: number;
  frame: Frame | null = null;
  reducedMotion = false;
  onTick: ((t: number) => void) | null = null;
  private raf = 0;
  // adaptive quality: drop to 1x pixel ratio if frames run long
  private frameEma = 16;
  private lastT = 0;
  private slowFrames = 0;
  private degraded = false;

  constructor(canvas: HTMLCanvasElement, shapes: ShapeData[], N: number) {
    this.N = N;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: "high-performance" });
    this.renderer.setClearColor(0x17181b, 1);
    this.renderer.autoClear = false;
    const pr = Math.min(window.devicePixelRatio, 2);
    this.renderer.setPixelRatio(pr);

    const rows = Math.ceil(N / TEX_W);
    const pos = new Float32Array(TEX_W * rows * SHAPE_IDS.length * 4);
    const att = new Float32Array(TEX_W * rows * SHAPE_IDS.length * 4);
    SHAPE_IDS.forEach((id, k) => {
      const s = shapes.find((x) => x.id === id)!;
      this.shapes[id] = s;
      this.index[id] = k;
      pos.set(s.points, k * rows * TEX_W * 4);
      att.set(s.attrs, k * rows * TEX_W * 4);
    });
    const mk = (d: Float32Array) => {
      const t = new THREE.DataTexture(d, TEX_W, rows * SHAPE_IDS.length, THREE.RGBAFormat, THREE.FloatType);
      t.needsUpdate = true;
      return t;
    };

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
        uPos: { value: mk(pos) },
        uAttr: { value: mk(att) },
        uRows: { value: rows },
        uA: { value: 0 }, uB: { value: 0 }, uMix: { value: 0 },
        uTime: { value: 0 },
        uSize: { value: 15 },
        uPR: { value: pr },
        uScatter: { value: 1 },
        uDensity: { value: 1 },
        uHi: { value: -1 }, uHiAmt: { value: 0 },
        uDepthTint: { value: 0 },
        uDim: { value: 0 },
        uTurn: { value: 0 }, uTurnMaskA: { value: 0 }, uTurnMaskB: { value: 0 },
        uTurnO: { value: new THREE.Vector3() },
        uTurnAx: { value: new THREE.Vector3(0, 0, 1) },
        uTravel: { value: 0 }, uDist: { value: 13 }, uRadius: { value: 1.6 },
        uDir: { value: new THREE.Vector3(0, 0, 1) },
        uFocus: { value: 7 }, uAperture: { value: 3.2 },
      },
    });
    this.points = new THREE.Points(geo, this.material);
    this.points.frustumCulled = false;
    this.scene.add(this.points);

    // floating motes (world space)
    const M = window.innerWidth < 768 ? 700 : 1400;
    const mg = new THREE.BufferGeometry();
    const mp = new Float32Array(M * 3), mr = new Float32Array(M * 4);
    for (let i = 0; i < M; i++) {
      mp[i * 3] = (Math.random() - 0.5) * 24;
      mp[i * 3 + 1] = (Math.random() - 0.5) * 6;
      mp[i * 3 + 2] = (Math.random() - 0.5) * 24;
      for (let k = 0; k < 4; k++) mr[i * 4 + k] = Math.random();
    }
    mg.setAttribute("position", new THREE.BufferAttribute(mp, 3));
    mg.setAttribute("aRnd", new THREE.BufferAttribute(mr, 4));
    this.moteMat = new THREE.ShaderMaterial({
      vertexShader: moteVert,
      fragmentShader: moteFrag,
      transparent: true,
      depthWrite: false,
      depthTest: false,
      blending: THREE.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uPR: { value: pr }, uFocus: { value: 7 }, uDim: { value: 0 }, uSpeed: { value: 0 } },
    });
    this.motes = new THREE.Points(mg, this.moteMat);
    this.motes.frustumCulled = false;
    this.scene.add(this.motes);

    this.bg = new THREE.ShaderMaterial({
      vertexShader: bgVert,
      fragmentShader: bgFrag,
      depthTest: false,
      depthWrite: false,
      uniforms: {
        uTime: { value: 0 }, uAspect: { value: 1 }, uDim: { value: 0 }, uTravel: { value: 0 },
        uParallax: { value: new THREE.Vector2() },
      },
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.bg);
    quad.frustumCulled = false;
    this.bgScene.add(quad);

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

  /** Small screens get bigger points; more particles get dimmer ones. */
  resize = () => {
    const w = window.innerWidth, h = window.innerHeight;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.bg.uniforms.uAspect.value = w / h;
    const ref = w < 700 ? 38000 : 76000; // counts the look was tuned at
    const k = Math.sqrt(ref / this.N);
    this.material.uniforms.uSize.value = (w < 700 ? 17 : 15) * Math.min(1.25, Math.max(0.8, h / 900)) * Math.max(0.86, Math.sqrt(k));
    this.material.uniforms.uDensity.value = Math.min(1, Math.pow(ref / this.N, 0.25));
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
    const t = (performance.now() - this.t0) / 1000;
    this.watchPerformance(t);
    const f = this.frame;
    const u = this.material.uniforms;
    u.uTime.value = t;
    this.moteMat.uniforms.uTime.value = this.reducedMotion ? 0 : t;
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
      const travel = f.a !== f.b && !this.reducedMotion ? 1 : 0;
      u.uTravel.value = travel;
      const flight = travel * Math.sin(Math.PI * f.mix);
      this.bg.uniforms.uDim.value = f.dim;
      this.bg.uniforms.uTravel.value = flight;
      this.moteMat.uniforms.uDim.value = f.dim;
      this.moteMat.uniforms.uSpeed.value = flight;

      // camera: eased between the two poses of the current transition
      const e = f.mix * f.mix * (3 - 2 * f.mix);
      const lerp = (a: number[], b: number[], i: number) => a[i] + (b[i] - a[i]) * e;
      this.pointerEased.lerp(this.pointer, 0.04);
      const px = this.reducedMotion ? 0 : this.pointerEased.x * 0.25;
      const py = this.reducedMotion ? 0 : this.pointerEased.y * 0.15;
      this.camera.position.set(lerp(f.camA.pos, f.camB.pos, 0) + px, lerp(f.camA.pos, f.camB.pos, 1) - py, lerp(f.camA.pos, f.camB.pos, 2));
      this.look.set(lerp(f.camA.look, f.camB.look, 0), lerp(f.camA.look, f.camB.look, 1), lerp(f.camA.look, f.camB.look, 2));
      this.camera.lookAt(this.look);
      let fov = (f.camA.fov ?? 32) + ((f.camB.fov ?? 32) - (f.camA.fov ?? 32)) * e + flight * 9;
      // Desktop framings are authored at 16:10. On narrower desktop windows keep
      // the horizontal field of view instead, so models hold the same place
      // beside the copy column rather than sliding into it.
      const aspect = this.camera.aspect;
      if (window.innerWidth >= 768 && aspect < REF_ASPECT) {
        fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) * (REF_ASPECT / aspect)));
      }
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
      // On wider desktop windows keep the vertical field of view but shift the
      // lens, so the model lands at the same fraction of the screen width it
      // was framed at (otherwise it drifts toward the centre and the copy).
      if (window.innerWidth >= 768 && aspect > REF_ASPECT) {
        this.camera.updateMatrixWorld();
        const v = this.tmp.set(0, 0, 0).applyMatrix4(this.camera.matrixWorldInverse);
        const depth = Math.max(0.1, -v.z);
        const tanH = Math.tan(THREE.MathUtils.degToRad(fov) / 2);
        const now = v.x / (depth * tanH * aspect);
        const ref = v.x / (depth * tanH * REF_ASPECT);
        this.camera.projectionMatrix.elements[8] = -(ref - now);
        this.camera.projectionMatrixInverse.copy(this.camera.projectionMatrix).invert();
      }
      this.points.rotation.y = f.spin + (this.reducedMotion ? 0 : Math.sin(t * 0.12) * 0.05);
      // direction of travel = toward the camera, expressed in shape space
      this.dirW.copy(this.camera.position).sub(this.look).normalize();
      this.qInv.copy(this.points.quaternion).invert();
      (u.uDir.value as THREE.Vector3).copy(this.dirW).applyQuaternion(this.qInv);
      const focus = this.camera.position.distanceTo(this.look);
      u.uDist.value = focus + 5;
      u.uFocus.value = focus;
      this.moteMat.uniforms.uFocus.value = focus;
      (this.bg.uniforms.uParallax.value as THREE.Vector2).copy(this.pointerEased);
    }
    this.bg.uniforms.uTime.value = t;
    this.points.updateMatrixWorld();
    this.camera.updateMatrixWorld();
    this.onTick?.(t);
    this.renderer.clear();
    this.renderer.render(this.bgScene, this.bgCam);
    this.renderer.render(this.scene, this.camera);
  }

  private watchPerformance(t: number) {
    const dt = (t - this.lastT) * 1000;
    this.lastT = t;
    if (this.degraded || document.hidden || dt <= 0 || dt > 250) return;
    this.frameEma += (dt - this.frameEma) * 0.05;
    this.slowFrames = this.frameEma > 26 ? this.slowFrames + 1 : 0;
    if (this.slowFrames > 120 && this.renderer.getPixelRatio() > 1) {
      this.degraded = true;
      this.renderer.setPixelRatio(1);
      this.material.uniforms.uPR.value = 1;
      this.moteMat.uniforms.uPR.value = 1;
      this.resize();
    }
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
    this.motes.geometry.dispose();
    this.moteMat.dispose();
    this.bg.dispose();
    this.renderer.dispose();
  }
}
