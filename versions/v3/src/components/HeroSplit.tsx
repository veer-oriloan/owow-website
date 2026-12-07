"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Drawing } from "./Drawing";

const DEMO = [
  { k: "01", t: "Head camera", s: "Egocentric video + depth" },
  { k: "02", t: "Wrist IMUs", s: "Both hands, 6-axis" },
  { k: "03", t: "The task", s: "Gearbox service, real tools" },
];
const DEPLOY = [
  { k: "→", t: "Same bench, same task", s: "Learned from the demonstration" },
  { k: "→", t: "Evaluated in the field", s: "Against the work it must do" },
];

/**
 * Demonstration | Deployment. Two technical drawings of the same workbench task
 * share one camera: a technician wearing capture sensors, and a robot arm doing
 * the job. A divider sweeps between them (and can be dragged).
 */
export function HeroSplit() {
  const [p, setP] = useState(100); // % of the stage showing the demonstration
  const [auto, setAuto] = useState(true);
  const [ready, setReady] = useState(false);
  const [lit, setLit] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const drag = useRef(false);

  // sequence: draw both, light the sensors, then start sweeping
  const onDrawn = useCallback(() => {
    [1, 2, 3].forEach((s, i) => setTimeout(() => setLit(s), 200 + i * 450));
    setTimeout(() => setReady(true), 1800);
  }, []);

  useEffect(() => {
    if (!auto || !ready) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    const t0 = performance.now();
    const period = 11000;
    const loop = (t: number) => {
      if (reduced) { setP(50); return; }
      const ph = ((t - t0) % period) / period; // 0..1
      // hold on the person, sweep to the robot, hold, sweep back
      const k = ph < 0.18 ? 0 : ph < 0.5 ? (ph - 0.18) / 0.32 : ph < 0.68 ? 1 : 1 - (ph - 0.68) / 0.32;
      const e = k * k * (3 - 2 * k);
      setP(100 - e * 100);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [auto, ready]);

  const move = (clientX: number) => {
    const r = box.current?.getBoundingClientRect();
    if (!r) return;
    setP(Math.max(0, Math.min(100, ((clientX - r.left) / r.width) * 100)));
  };

  const demoOn = p > 50;
  const demoLayers = ["headcam", "imu", "task"].slice(0, lit);

  return (
    <div className="stage dots grid lg:grid-cols-[230px_minmax(0,1fr)_230px]">
      {/* left: the demonstration */}
      <aside className="relative z-[2] order-2 flex flex-col justify-end gap-4 border-t border-[var(--line)] p-6 lg:order-1 lg:border-t-0 lg:border-r lg:p-7">
        <span className={`mono transition-colors ${demoOn ? "text-[var(--fg)]" : "text-[var(--fg-3)]"}`}>Demonstration</span>
        <p className="text-[14px] leading-relaxed text-fg-2">A person does the task, wearing the sensors. Every sense is captured, together.</p>
        <ul className="m-0 flex list-none flex-col gap-2 p-0">
          {DEMO.map((d, i) => (
            <li key={d.k} className="flex items-start gap-3 text-[13px] transition-opacity duration-500" style={{ opacity: lit > i ? 1 : 0.25 }}>
              <span className="mono mt-[3px] text-[var(--accent)]">{d.k}</span>
              <span><span className="text-fg">{d.t}</span><br /><span className="text-fg-3">{d.s}</span></span>
            </li>
          ))}
        </ul>
      </aside>

      {/* centre: the two drawings + divider */}
      <div className="relative order-1 lg:order-2">
        <div
          ref={box}
          className="split relative mx-auto aspect-[1050/769] w-full max-w-[860px] select-none"
          onPointerDown={(e) => { drag.current = true; setAuto(false); (e.target as Element).setPointerCapture?.(e.pointerId); move(e.clientX); }}
          onPointerMove={(e) => drag.current && move(e.clientX)}
          onPointerUp={() => { drag.current = false; }}
        >
          <div className="layer" style={{ clipPath: `inset(0 0 0 ${p}%)` }}>
            <Drawing name="deploy" play totalMs={2600} strokeWidth={1.45} highlight={ready || lit >= 3 ? ["robot"] : []} title="Technical drawing: a robot arm on a pedestal services a gearbox at a workbench (deployment)" />
          </div>
          <div className="layer" style={{ clipPath: `inset(0 ${100 - p}% 0 0)` }}>
            <Drawing name="worker" play totalMs={2400} strokeWidth={1.45} highlight={demoLayers} onDrawn={onDrawn} title="Technical drawing: a technician wearing a head camera and wrist sensors services a gearbox at the same workbench (demonstration)" />
          </div>
          <div className="divider" style={{ left: `${p}%`, opacity: ready ? 1 : 0, transition: "opacity .6s" }}>
            <button
              type="button"
              className="handle"
              aria-label="Drag to compare demonstration and deployment"
              onKeyDown={(e) => {
                if (e.key === "ArrowLeft") { setAuto(false); setP((v) => Math.max(0, v - 5)); }
                if (e.key === "ArrowRight") { setAuto(false); setP((v) => Math.min(100, v + 5)); }
              }}
            >
              <svg viewBox="0 0 20 20" fill="none" aria-hidden><path d="M7 5l-4 5 4 5M13 5l4 5-4 5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </button>
          </div>
          <span className="side left-3" data-on={demoOn}>Demonstration</span>
          <span className="side right-3" data-on={!demoOn}>Deployment</span>
        </div>
        <div className="stage-meta bottom-3 left-1/2 hidden -translate-x-1/2 sm:flex">
          <span>Same bench</span><span className="text-[var(--accent)]">·</span><span>Same task</span><span className="text-[var(--accent)]">·</span><span>Illustrative</span>
        </div>
      </div>

      {/* right: the deployment */}
      <aside className="relative z-[2] order-3 flex flex-col justify-end gap-4 border-t border-[var(--line)] p-6 lg:border-t-0 lg:border-l lg:p-7">
        <span className={`mono transition-colors ${!demoOn ? "text-[var(--fg)]" : "text-[var(--fg-3)]"}`}>Deployment</span>
        <p className="text-[14px] leading-relaxed text-fg-2">A robot does the same work, trained on what people showed it.</p>
        <ul className="m-0 flex list-none flex-col gap-2 p-0">
          {DEPLOY.map((d) => (
            <li key={d.t} className="flex items-start gap-3 text-[13px]">
              <span className="mono mt-[3px] text-[var(--accent)]">{d.k}</span>
              <span><span className="text-fg">{d.t}</span><br /><span className="text-fg-3">{d.s}</span></span>
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}
