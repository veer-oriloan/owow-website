/**
 * The scroll story. Each "stop" is one screen of scrolling: a particle scene,
 * a camera framing and (optionally) callouts pinned to parts of the model.
 * Copy is taken from facts already published on owowlabs.ai.
 */
import type { CamPose } from "./stage";
import type { ShapeId } from "./shapes";
import { TAG } from "./shapes";

export type Callout = { anchor: string; label: string; sub?: string; dx: number; dy: number };

export type Stop = {
  shape: ShapeId;
  cam: CamPose;
  /** camera when the viewport is narrow (text sits under the model) */
  camMobile?: CamPose;
  spin: number;
  spinRange?: number;
  fig: string;
  callouts?: Callout[];
  highlight?: number;
  depthTint?: number;
  turn?: number; // amplitude of the wrench turn
  sense?: "sight" | "sound" | "motion" | "touch" | "fused";
};

const C = (pos: [number, number, number], look: [number, number, number], fov = 32): CamPose => ({ pos, look, fov });

export const STOPS: Stop[] = [
  // ---- 01 HERO / the story
  { shape: "knot", cam: C([0, 0, 7.9], [-1.55, 0.05, 0]), camMobile: C([0, -0.7, 11.4], [0, -1.6, 0], 36), spin: 0, spinRange: 0.9, fig: "Rope, trefoil knot" },
  { shape: "arm", cam: C([0.3, 0.7, 7.6], [1.05, 0.1, 0]), camMobile: C([0.3, 0.6, 9.4], [0, -0.8, 0], 36), spin: -0.2, spinRange: 0.5, fig: "Six-axis industrial arm" },
  { shape: "terrain", cam: C([0, 1.25, 6.4], [0.4, 0.05, -1.2], 40), camMobile: C([0, 1.6, 7.2], [0, -0.2, -1.2], 44), spin: 0, spinRange: 0.25, fig: "The real world, unscraped" },
  {
    shape: "worker", cam: C([0, 0.45, 7.2], [0.95, 0.15, 0]), camMobile: C([0, 0.4, 9.8], [0, -0.8, 0], 36), spin: -0.1, spinRange: 0.45, fig: "Capture session, gearbox service",
    callouts: [
      { anchor: "headcam_body", label: "Head camera", sub: "Egocentric view", dx: -150, dy: -70 },
      { anchor: "imu_r", label: "Wrist sensors", sub: "Both hands, in motion", dx: -170, dy: 70 },
      { anchor: "gearbox", label: "The task", sub: "Real work, real tools", dx: 120, dy: -110 },
    ],
  },
  { shape: "hand", cam: C([0, 0.2, 7.0], [0.9, 0.1, 0]), camMobile: C([0, 0.2, 8.6], [0, -0.7, 0], 36), spin: 0, spinRange: 0.35, fig: "Hand, wrench, flange bolt", turn: 0.12 },

  // ---- 02 SENSES (same model, one signal at a time)
  {
    shape: "hand", cam: C([0.2, 0.07, 7.2], [0.42, 0.05, 0]), camMobile: C([0.2, 0.3, 9.8], [0, -0.1, 0], 36), spin: 0.3, spinRange: 0.15, fig: "Signal 01 / Sound",
    sense: "sound", highlight: TAG.bolt, turn: 0.22,
    callouts: [{ anchor: "bolt_main", label: "Contact audio", sub: "The work makes sound", dx: -190, dy: 80 }],
  },
  {
    shape: "hand", cam: C([0.5, 0.17, 7.2], [0.42, 0.05, 0]), camMobile: C([0.4, 0.3, 9.8], [0, -0.1, 0], 36), spin: 0.25, spinRange: 0.15, fig: "Signal 02 / Sight, depth + 6DoF",
    sense: "sight", highlight: TAG.wrench, depthTint: 1, turn: 0.22,
    callouts: [{ anchor: "wrench_ring", label: "6DoF pose", sub: "Tool, tracked in 3D", dx: -190, dy: 150 }],
  },
  {
    shape: "hand", cam: C([-0.2, 0.27, 7.2], [0.42, 0.05, 0]), camMobile: C([-0.2, 0.5, 9.8], [0, -0.1, 0], 36), spin: 0.35, spinRange: 0.15, fig: "Signal 03 / Motion",
    sense: "motion", highlight: TAG.imu, turn: 0.3,
    callouts: [{ anchor: "imu_module", label: "Wrist IMU", sub: "Joint physics, in time", dx: 150, dy: 90 }],
  },
  {
    shape: "hand", cam: C([0.1, 0.04, 6.8], [0.38, 0.05, 0]), camMobile: C([0.1, 0.25, 9.2], [0, -0.05, 0], 36), spin: 0.4, spinRange: 0.15, fig: "Signal 04 / Touch",
    sense: "touch", highlight: TAG.fingertip, turn: 0.18,
    callouts: [{ anchor: "index_j3", label: "Contact", sub: "Grip, force, care", dx: 160, dy: -100 }],
  },
  { shape: "hand", cam: C([0.3, 0.1, 7.6], [0.45, 0.02, 0]), camMobile: C([0.3, 0.35, 10.2], [0, -0.15, 0], 36), spin: 0.45, spinRange: 0.2, fig: "Fused signal", sense: "fused", depthTint: 0.35, turn: 0.22 },

  // ---- 03 WHERE ROBOTS CLOCK IN
  { shape: "manufacturing", cam: C([0, 0.70, 8.2], [0.15, -0.45, 0]), camMobile: C([0, 0.9, 13], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 01 / Manufacturing" },
  { shape: "electronics", cam: C([0, 1.00, 8.3], [0.05, -0.55, 0]), camMobile: C([0, 1.2, 12], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 02 / Electronics assembly" },
  { shape: "logistics", cam: C([0, 0.70, 8.2], [0.15, -0.45, 0]), camMobile: C([0, 0.9, 13], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 03 / Logistics" },
  { shape: "retail", cam: C([0, 0.90, 8.6], [0.15, -0.25, 0]), camMobile: C([0, 0.9, 13], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 04 / Retail" },
  { shape: "hospitality", cam: C([0, 0.90, 8.0], [0.15, -0.50, 0]), camMobile: C([0, 1.1, 12], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 05 / Hospitality" },
  { shape: "agriculture", cam: C([0, 1.10, 8.0], [0.15, -0.60, 0]), camMobile: C([0, 1.3, 13], [0, -0.9, 0], 36), spin: 0, spinRange: 0.5, fig: "Environment 06 / Agriculture" },
];

export const SECTIONS = [
  { id: "story", label: "Capture", start: 0, count: 5 },
  { id: "senses", label: "Senses", start: 5, count: 5 },
  { id: "field", label: "Field", start: 10, count: 6 },
] as const;

/** Scroll length of one stop, in viewport heights. */
export const STOP_VH = 1.2;
/** Extra scroll after a section's last stop, so it holds before sliding away. */
export const TAIL_VH = 0.8;
export const sectionHeight = (count: number) => `${(count * STOP_VH + TAIL_VH) * 100}vh`;

export const LINKS = {
  founder: "https://calendly.com/useowow/ds?back=1",
  partner: "https://calendly.com/useowow/vendor",
};
