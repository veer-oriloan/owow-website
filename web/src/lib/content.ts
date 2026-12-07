import { asset } from "@/lib/asset";

/**
 * All site copy in one place. Claims are limited to what's already published
 * on owowlabs.ai (and agreed in the handoff): no invented metrics, clients,
 * datasets or testimonials. Every drawing is an illustrative reconstruction.
 */
export const LINKS = {
  founder: "https://calendly.com/useowow/ds?back=1",
  partner: "https://calendly.com/useowow/vendor",
};

export const TAGLINE = "From demonstration to deployment.";
export const POSITIONING = "The data and deployment layer for Physical AI.";

export const NAV = [
  { href: "/#capture", label: "Capture" },
  { href: "/#layer", label: "How it works" },
  { href: "/#senses", label: "Senses" },
  { href: "/#industries", label: "Industries" },
  { href: "/#partners", label: "Partners" },
  { href: "/about", label: "Our story" },
];

export type SenseKey = "sound" | "sight" | "motion" | "touch" | "fused";

export const SENSES: {
  key: SenseKey;
  n: string;
  name: string;
  title: string;
  body: string;
  layers: string[];
  channel: string;
}[] = [
  {
    key: "sound", n: "01", name: "Sound",
    title: "Speech, prosody, code-switching, disfluencies.",
    body: "And the sound of the work itself: a ratchet catching, a bolt seating, a tool slipping.",
    layers: ["bolt"], channel: "audio · contact mic",
  },
  {
    key: "sight", n: "02", name: "Sight",
    title: "Egocentric hand–object manipulation, 6DoF pose, depth.",
    body: "What the hands see, where the tool is in space, and how far everything sits from the lens.",
    layers: ["wrench"], channel: "video · depth · 6DoF",
  },
  {
    key: "motion", n: "03", name: "Motion",
    title: "Moving through space — joint physics and navigation.",
    body: "How a wrist turns under load. How a body crosses a room to reach the next task.",
    layers: ["imu"], channel: "imu · 6-axis",
  },
  {
    key: "touch", n: "04", name: "Touch",
    title: "Grip, force, care.",
    body: "The part of the task that can’t be learned from pixels alone.",
    layers: ["hand"], channel: "grip · contact",
  },
  {
    key: "fused", n: "05", name: "Fused",
    title: "Captured together. Structured together. Verified in layers.",
    body: "So a model learns the whole act — what was seen, heard, moved and felt — not a slice of it.",
    layers: ["bolt", "wrench", "imu", "hand"], channel: "all channels · synced",
  },
];

export const PROCESS = [
  { n: "01", title: "Start from the failures", body: "We begin where your model breaks — the states its data never confronted." },
  { n: "02", title: "Design the collection", body: "Tasks, places, sensors and coverage, aimed squarely at those gaps." },
  { n: "03", title: "Capture demonstrations", body: "Real people doing real work, in real workplaces, through our partner network." },
  { n: "04", title: "Structure and verify", body: "Every channel synced, labelled and checked in layers before it reaches you." },
  { n: "05", title: "Evaluate toward deployment", body: "Continuous evaluation against the tasks the robot must perform where it’s deployed." },
];

export const INDUSTRIES = [
  { key: "manufacturing", plate: "01", name: "Manufacturing", title: "Assembly lines, machine tending, and the tool work between them.", tasks: ["Assembly", "Machine tending", "Inspection"] },
  { key: "electronics", plate: "02", name: "Electronics assembly", title: "Millimetre-scale placement, where a slip is a defect.", tasks: ["Pick & place", "Rework", "Cable routing"] },
  { key: "logistics", plate: "03", name: "Logistics", title: "Picking, packing, and palletising at the pace of a shift.", tasks: ["Picking", "Packing", "Palletising"] },
  { key: "retail", plate: "04", name: "Retail", title: "Restocking, facing, and finding things on crowded shelves.", tasks: ["Restocking", "Facing", "Search"] },
  { key: "hospitality", plate: "05", name: "Hospitality", title: "Turning rooms and carrying trays — care, at speed.", tasks: ["Room turnover", "Tray service", "Linen"] },
  { key: "agriculture", plate: "06", name: "Agriculture", title: "Uneven ground, living plants, and produce that bruises.", tasks: ["Harvest", "Sorting", "Crating"] },
];

export const WHO = [
  { name: "Physical AI", sub: "Whole-body manipulation" },
  { name: "World models", sub: "Physics, space, time" },
  { name: "Foundation models", sub: "Multimodal pre-training" },
  { name: "Audio / voice AI", sub: "Speech in the wild" },
];

/** Example of how a delivered capture is structured (format illustration, not a real dataset). */
export const MANIFEST = [
  { file: "ego_rgb.mp4", what: "Egocentric video", tag: "sight" },
  { file: "depth.exr", what: "Depth, per frame", tag: "sight" },
  { file: "tool_pose.json", what: "6DoF tool pose", tag: "sight" },
  { file: "audio_contact.wav", what: "Speech + contact audio", tag: "sound" },
  { file: "imu_l.csv · imu_r.csv", what: "Both wrists, 6-axis", tag: "motion" },
  { file: "grip.csv", what: "Grip + contact events", tag: "touch" },
  { file: "labels.json", what: "Task steps, outcomes", tag: "struct" },
  { file: "qa_report.pdf", what: "Layered QA sign-off", tag: "qa" },
];

export const STORY = [
  {
    n: "01", image: asset("/renders/hero/robot_00.webp"), kicker: "The problem",
    title: "Robots learn from what they’re shown.",
    body: "Physical AI models don’t fail for lack of data hours. They fail because the data they trained on never confronted the states that matter.",
  },
  {
    n: "02", image: asset("/renders/env/agriculture.webp"), kicker: "The gap",
    title: "Text was already on the internet, waiting to be scraped. The real world isn’t.",
    body: "There is no archive of how people actually turn a bolt, stock a shelf or pick fruit, with every sense recorded. It has to be captured.",
  },
  {
    n: "03", image: asset("/renders/hero/human_20.webp"), kicker: "The demonstration",
    title: "Every usable hour has to be captured by someone, somewhere, doing something real.",
    body: "There’s no shortcut for that. So we don’t scrape. We go and get it — with people at work, in real places, wearing the sensors.",
  },
  {
    n: "04", image: asset("/renders/hand.webp"), kicker: "The data",
    title: "People, cameras, pipelines — and the QA to make it worth training on.",
    body: "We start from the model’s failures, then connect targeted collection, layered quality checks and continuous evaluation to the tasks it must perform.",
  },
  {
    n: "05", image: asset("/renders/hero/robot_47.webp"), kicker: "The deployment",
    title: "From demonstration to deployment.",
    body: "The same task, learned from people and carried out by a robot, where the work actually happens. That is the layer we build: the data and deployment layer for Physical AI.",
  },
];
