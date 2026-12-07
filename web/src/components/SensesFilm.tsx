"use client";

import { useEffect, useRef, useState } from "react";
import { SENSES, type SenseKey } from "@/lib/content";

const CYCLE_MS = 2500;
type A = Record<string, [number, number]>;

function Overlay({ a, sense }: { a: A; sense: SenseKey }) {
  const on = (k: SenseKey) => sense === k || sense === "fused";
  const vis = (k: SenseKey) => ({ opacity: on(k) ? 1 : 0, transition: "opacity .45s" });
  const P = (k: string) => (a[k] ? [a[k][0] * 1600, a[k][1] * 1200] : null);
  const bolt = P("bolt_main"), ring = P("wrench_ring"), jaw = P("wrench_jaw_head"), imu = P("imu_module");
  const tips = ["thumb_j3", "index_j3", "middle_j3", "ring_j3", "pinky_j3"].map(P).filter(Boolean) as number[][];
  return (
    <svg viewBox="0 0 1600 1200" className="absolute inset-0 h-full w-full" fill="none" aria-hidden>
      {bolt && (
        <g style={vis("sound")} stroke="#ff5a1f" strokeWidth="2.5">
          {[0, 1, 2].map((i) => (
            <circle key={i} cx={bolt[0]} cy={bolt[1]} r="300" style={{ transformBox: "fill-box", transformOrigin: "center", animation: `ringS 2.2s ${i * 0.7}s cubic-bezier(.2,.6,.3,1) infinite` }} />
          ))}
          <circle cx={bolt[0]} cy={bolt[1]} r="7" fill="#ff5a1f" />
        </g>
      )}
      {ring && jaw && (
        <g style={vis("sight")}>
          {(() => {
            const x0 = Math.min(ring[0], jaw[0]) - 70, x1 = Math.max(ring[0], jaw[0]) + 70, y0 = Math.min(ring[1], jaw[1]) - 70, y1 = Math.max(ring[1], jaw[1]) + 70, c = 28;
            return (
              <>
                <path d={`M${x0} ${y0 + c}V${y0}H${x0 + c}M${x1 - c} ${y0}H${x1}V${y0 + c}M${x1} ${y1 - c}V${y1}H${x1 - c}M${x0 + c} ${y1}H${x0}V${y1 - c}`} stroke="#ff5a1f" strokeWidth="3" />
                <rect x={x0} y={y0 - 34} width="300" height="26" fill="#ff5a1f" />
                <text x={x0 + 8} y={y0 - 15} fill="#0f0f0e" fontFamily="var(--font-mono)" fontSize="15" letterSpacing="1">WRENCH · 6DOF · DEPTH</text>
              </>
            );
          })()}
          <g transform={`translate(${ring[0]} ${ring[1]})`} strokeWidth="3">
            <path d="M0 0L140 -40" stroke="#ff5a1f" /><path d="M0 0L-10 -140" stroke="#f2efe8" /><path d="M0 0L-80 80" stroke="#6c9bea" />
          </g>
        </g>
      )}
      {imu && (
        <g style={vis("motion")}>
          <path id="arcM" d={`M${imu[0] - 220} ${imu[1] + 70}A300 300 0 0 1 ${imu[0] + 220} ${imu[1] + 70}`} stroke="#ff5a1f" strokeWidth="3" strokeDasharray="4 12" />
          <circle r="11" fill="#ff5a1f">
            <animateMotion dur="2.2s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1">
              <mpath href="#arcM" />
            </animateMotion>
          </circle>
        </g>
      )}
      <g style={vis("touch")}>
        {tips.map((t, i) => (
          <g key={i}>
            <circle cx={t[0]} cy={t[1]} r="26" fill="rgba(255,90,31,.25)" stroke="#ff5a1f" strokeWidth="2" style={{ animation: `pulse 1.4s ${i * 0.12}s infinite` }} />
            <circle cx={t[0]} cy={t[1]} r="5" fill="#ff5a1f" />
          </g>
        ))}
      </g>
    </svg>
  );
}

export function SensesFilm() {
  const [idx, setIdx] = useState(0);
  const [auto, setAuto] = useState(true);
  const [visible, setVisible] = useState(false);
  const [p, setP] = useState(0);
  const [a, setA] = useState<A | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const s = SENSES[idx];

  useEffect(() => { fetch("/renders/hand.json").then((r) => r.json()).then(setA).catch(() => {}); }, []);
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { threshold: 0.3 });
    if (root.current) io.observe(root.current);
    return () => io.disconnect();
  }, []);
  useEffect(() => {
    if (!auto || !visible) return;
    let raf = 0;
    const t0 = performance.now();
    const loop = (t: number) => {
      const k = (t - t0) / CYCLE_MS;
      if (k >= 1) { setIdx((i) => (i + 1) % SENSES.length); setP(0); return; }
      setP(k);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [auto, visible, idx]);

  return (
    <div ref={root} className="grid items-center gap-10 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] lg:gap-16">
      <div className="relative aspect-[4/3] w-full">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/renders/hand.webp" alt="Render: a technician’s hand turns a cover bolt with a wrench, a motion sensor on the wrist" className="fade-edges absolute inset-0 h-full w-full mix-blend-lighten" />
        {a && <Overlay a={a} sense={s.key} />}
        <div className="vf" style={{ ["--vf-inset" as string]: "4%" }}><i /><i /><i /><i /></div>
        <div className="hud absolute left-[6%] top-[6%] flex gap-4"><span className="rec">Signal {s.n}</span><span className="dim">{s.channel}</span></div>
      </div>

      <div>
        <ul className="m-0 list-none p-0" role="tablist" aria-label="Senses">
          {SENSES.map((x, i) => (
            <li key={x.key} className="border-t border-[var(--line)] last:border-b">
              <button
                role="tab"
                aria-selected={i === idx}
                onClick={() => { setAuto(false); setIdx(i); }}
                className="group relative flex w-full items-baseline gap-5 bg-transparent py-4 text-left"
              >
                <span className={`hud ${i === idx ? "!text-[var(--accent)]" : "dim"}`}>{x.n}</span>
                <span className={`md transition-colors duration-300 ${i === idx ? "text-[var(--fg)]" : "text-[#4d4b46] group-hover:text-[var(--fg-2)]"}`}>{x.name}</span>
                {auto && i === idx && <span className="absolute bottom-[-1px] left-0 h-[2px] bg-[var(--accent)]" style={{ width: `${p * 100}%` }} />}
              </button>
            </li>
          ))}
        </ul>
        <div className="mt-8 min-h-[150px]" aria-live={auto ? "off" : "polite"}>
          <p className="text-[19px] leading-snug text-[var(--fg)]">{s.title}</p>
          <p className="mt-3 max-w-[44ch] text-[15px] leading-relaxed text-fg-3">{s.body}</p>
        </div>
      </div>
    </div>
  );
}
