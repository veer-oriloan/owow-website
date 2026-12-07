/**
 * Main-thread entry for building the particle shapes: runs the sampling in a
 * Web Worker (shapes.worker.ts) and falls back to the main thread if workers
 * are unavailable. Kept separate from shapes.ts so the worker bundle does not
 * import itself.
 */
import { buildShapes, fromWire, type ShapeData, type WireShape } from "./shapes";

/** Build every shape off the main thread (falls back to inline if workers fail). */
export function loadShapes(N: number, onProgress?: (p: number) => void): Promise<ShapeData[]> {
  return new Promise((resolve, reject) => {
    let worker: Worker | null = null;
    const inline = () => buildShapes(N, onProgress, window.location.origin).then(resolve, reject);
    try {
      worker = new Worker(new URL("./shapes.worker.ts", import.meta.url), { type: "module" });
    } catch {
      inline();
      return;
    }
    worker.onmessage = (e: MessageEvent) => {
      const m = e.data;
      if (m.type === "progress") onProgress?.(m.p);
      else if (m.type === "done") {
        resolve((m.shapes as WireShape[]).map(fromWire));
        worker?.terminate();
      } else if (m.type === "error") {
        console.warn("shape worker failed, sampling inline:", m.message);
        worker?.terminate();
        inline();
      }
    };
    worker.onerror = (err) => {
      console.warn("shape worker error, sampling inline", err.message);
      worker?.terminate();
      inline();
    };
    worker.postMessage({ N, base: window.location.origin });
  });
}
