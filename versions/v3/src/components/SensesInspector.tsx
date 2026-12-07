"use client";

import { useEffect, useRef, useState } from "react";
import { Drawing, type DrawingData } from "./Drawing";
import { SENSES, type SenseKey } from "@/lib/content";

const CYCLE_MS = 2500;

/** A small live trace for the selected channel. */
function Trace({ kind }: { kind: SenseKey }) {
  const ref = useRef<SVGPathElement>(null);
  useEffect(() => {
    let raf = 0;
    const W = 600, H = 80;
    const loop = (t: number) => {
      const s = t / 1000;
      let d = "";
      for (let x = 0; x <= W; x += 4) {
        const u = x / W * 12 + s * 2.2;
        let y = 0;
        if (kind === "sound") y = Math.sin(u * 9) * Math.sin(u * 0.9) * (0.4 + 0.6 * Math.abs(Math.sin(u * 0.35))) * 0.9;
        else if (kind === "sight") y = Math.round((Math.sin(u * 1.1) * 0.6 + Math.sin(u * 2.7) * 0.3) * 4) / 4;
        else if (kind === "motion") y = Math.sin(u * 1.3) * 0.65 + Math.sin(u * 4.1) * 0.12;
        else if (kind === "touch") y = Math.max(0, Math.sin(u * 0.8 - 1)) * 0.95 - 0.45 + Math.sin(u * 13) * 0.03;
        else y = (Math.sin(u * 9) * 0.25 + Math.sin(u * 1.3) * 0.4 + Math.round(Math.sin(u * 1.1) * 3) / 10) * 0.9;
        d += `${x ? "L" : "M"}${x} ${(H / 2 - y * (H / 2 - 6)).toFixed(1)}`;
      }
      ref.current?.setAttribute("d", d);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [kind]);
  return (
    <svg viewBox="0 0 600 80" preserveAspectRatio="none" className="h-[64px] w-full" aria-hidden>
      {[20, 40, 60].map((y) => <line key={y} x1="0" x2="600" y1={y} y2={y} stroke="rgba(255,255,255,.07)" />)}
      <path ref={ref} fill="none" stroke="var(--accent)" strokeWidth="1.6" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

function Overlay({ d, sense }: { d: DrawingData; sense: SenseKey }) {
  const A = d.anchors;
  const on = (k: SenseKey) => sense === k || sense === "fused";
  const style = (k: SenseKey) => ({ opacity: on(k) ? (sense === "fused" ? 0.7 : 1) : 0, transition: "opacity .5s" });
  const bolt = A.bolt_main, ring = A.wrench_ring, jaw = A.wrench_jaw_head, imu = A.imu_module;
  const tips = ["thumb_j3", "index_j3", "middle_j3", "ring_j3", "pinky_j3"].map((k) => A[k]).filter(Boolean);
  return (
    <g fill="none" stroke="var(--accent)" strokeWidth="2">
      {/* sound: contact rings from the bolt */}
      {bolt && (
        <g style={style("sound")}>
          {[0, 1, 2].map((i) => (
            <circle key={i} cx={bolt[0]} cy={bolt[1]} r="190" style={{ transformBox: "fill-box", transformOrigin: "center", animation: `ringS 2.4s ${i * 0.8}s cubic-bezier(.2,.6,.3,1) infinite` }} />
          ))}
        </g>
      )}
      {/* sight: tracked box + pose axes on the tool */}
      {ring && jaw && (
        <g style={style("sight")}>
          {(() => {
            const x0 = Math.min(jaw[0], ring[0]) - 80, x1 = Math.max(jaw[0], ring[0]) + 80, y0 = Math.min(jaw[1], ring[1]) - 85, y1 = Math.max(jaw[1], ring[1]) + 85, c = 22;
            return (
              <>
                <path d={`M${x0} ${y0 + c}V${y0}H${x0 + c}M${x1 - c} ${y0}H${x1}V${y0 + c}M${x1} ${y1 - c}V${y1}H${x1 - c}M${x0 + c} ${y1}H${x0}V${y1 - c}`} strokeWidth="2.4" />
                <text x={x0} y={y0 - 14} fill="var(--accent)" stroke="none" fontFamily="var(--mono)" fontSize="22" letterSpacing="2">TOOL · WRENCH — 6DOF TRACKED</text>
              </>
            );
          })()}
          <g transform={`translate(${ring[0]} ${ring[1]})`} strokeWidth="2.4">
            <path d="M0 0L120 -36" /><path d="M0 0L-14 -120" stroke="var(--ink)" /><path d="M0 0L-70 70" stroke="#5b8de0" />
          </g>
        </g>
      )}
      {/* motion: swept arc around the wrist IMU */}
      {imu && (
        <g style={style("motion")}>
          <path id="imuArc" d={`M${imu[0] - 170} ${imu[1] + 40}A240 240 0 0 1 ${imu[0] + 170} ${imu[1] + 40}`} strokeDasharray="3 9" strokeWidth="2.4" />
          <circle r="9" fill="var(--accent)" stroke="none">
            <animateMotion dur="2.6s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1">
              <mpath href="#imuArc" />
            </animateMotion>
          </circle>
        </g>
      )}
      {/* touch: contact points at the fingertips */}
      <g style={style("touch")}>
        {tips.map((t, i) => (
          <g key={i}>
            <circle cx={t[0]} cy={t[1]} r="20" fill="var(--accent-soft)" style={{ animation: `pulse 1.6s ${i * 0.15}s infinite` }} />
            <circle cx={t[0]} cy={t[1]} r="5" fill="var(--accent)" stroke="none" />
          </g>
        ))}
      </g>
    </g>
  );
}

export function SensesInspector() {
  const [idx, setIdx] = useState(0);
  const [auto, setAuto] = useState(true);
  const [visible, setVisible] = useState(false);
  const [p, setP] = useState(0);
  const root = useRef<HTMLDivElement>(null);
  const s = SENSES[idx];

  useEffect(() => {
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { threshold: 0.35 });
    if (root.current) io.observe(root.current);
    return () => io.disconnect();
  }, []);

  useEffect(() => {
    if (!auto || !visible) return;
    let raf = 0;
    const t0 = performance.now();
    const loop = (t: number) => {
      const k = (t - t0) / CYCLE_MS;
      if (k >= 1) {
        setIdx((i) => (i + 1) % SENSES.length);
        setP(0);
        return;
      }
      setP(k);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [auto, visible, idx]);

  const pick = (i: number) => {
    setAuto(false);
    setIdx(i);
    setP(1);
  };

  return (
    <div ref={root} className="stage grid lg:grid-cols-[1.15fr_1fr]">
      <div className="stage dots relative min-h-[420px] !rounded-none !border-0 border-b border-[var(--line)] lg:border-r">
        <div className="stage-meta left-6 top-5">Sensory capture</div>
        <div className="stage-meta right-6 top-5 tnum">{s.n} / 05</div>
        <div className="absolute inset-[9%_4%_4%_4%] flex items-center justify-center">
          <Drawing
            name="hand"
            totalMs={2600}
            strokeWidth={1.8}
            highlight={s.layers}
            className="h-full w-full"
            title="Technical drawing: a gloved hand turns a flange bolt with a combination wrench, wearing a wrist sensor"
            overlay={(d) => <Overlay d={d} sense={s.key} />}
          />
        </div>
      </div>
      <div className="flex flex-col gap-8 p-5 sm:p-7 md:p-10">
        <div className="seg" role="tablist" aria-label="Senses">
          {SENSES.map((x, i) => (
            <button key={x.key} role="tab" aria-selected={i === idx} onClick={() => pick(i)}>
              <span className="n">{x.n}</span><span className="nm">{x.name}</span>
              {auto && i === idx && <span className="prog" style={{ ["--p" as string]: p }} />}
            </button>
          ))}
        </div>
        <div className="flex min-h-[210px] flex-1 flex-col justify-center gap-5" aria-live={auto ? "off" : "polite"}>
          <span className="mono muted">Signal {s.n} — {s.name}</span>
          <h3 className="h3 max-w-[20ch]">{s.title}</h3>
          <p className="max-w-[46ch] text-[15px] leading-relaxed text-fg-2">{s.body}</p>
        </div>
        <div className="border-t border-[var(--line)] pt-5">
          <div className="mb-2 flex justify-between">
            <span className="mono muted">Channel</span>
            <span className="mono text-fg-2">{s.channel}</span>
          </div>
          <Trace kind={s.key} />
        </div>
      </div>
    </div>
  );
}
