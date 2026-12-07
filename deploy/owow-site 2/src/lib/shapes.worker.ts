/// <reference lib="webworker" />
import { buildShapes, toWire } from "./shapes";

self.onmessage = async (e: MessageEvent<{ N: number; base: string }>) => {
  try {
    const shapes = await buildShapes(e.data.N, (p) => self.postMessage({ type: "progress", p }), e.data.base);
    const wire = shapes.map(toWire);
    const transfer = wire.flatMap((w) => [w.points.buffer, w.attrs.buffer]);
    (self as unknown as Worker).postMessage({ type: "done", shapes: wire }, transfer);
  } catch (err) {
    self.postMessage({ type: "error", message: String(err) });
  }
};
