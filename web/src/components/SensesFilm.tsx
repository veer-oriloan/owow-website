"use client";

import { useEffect, useState } from "react";
import { SENSES, type SenseKey } from "@/lib/content";
import { scrollToY } from "@/lib/scroll";
import { seg, useProgress } from "@/lib/useProgress";
import { asset } from "@/lib/asset";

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

/** Scroll window used by the steps: a short lead-in and lead-out so the first and last sense get a full beat. */
const IN = 0.04, OUT = 0.96;

/**
 * "Four senses. One fused signal." — a pinned section: the page holds still while scrolling walks through
 * Sound → Sight → Motion → Touch → Fused, so every layer is seen before the page moves on.
 */
export function SensesFilm() {
  const [ref, p] = useProgress<HTMLElement>("pin");
  const [a, setA] = useState<A | null>(null);
  const n = SENSES.length;
  const q = seg(p, IN, OUT) * n;
  const idx = Math.min(n - 1, Math.floor(q));
  const sp = Math.min(1, q - idx);
  const s = SENSES[idx];

  useEffect(() => { fetch(asset("/renders/hand.json")).then((r) => r.json()).then(setA).catch(() => {}); }, []);

  /** Clicking a step scrolls to the middle of that step's stretch of the pinned section. */
  const go = (i: number) => {
    const el = ref.current;
    if (!el) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    const span = el.offsetHeight - window.innerHeight;
    scrollToY(top + span * (IN + (OUT - IN) * ((i + 0.5) / n)));
  };

  return (
    <section ref={ref} id="senses" className="relative h-[470svh]" aria-labelledby="senses-h">
      <div className="sticky top-0 flex h-[100svh] items-center overflow-hidden">
        <div className="wrap grid w-full gap-x-16 gap-y-5 pt-[68px] lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)] lg:gap-y-8">
          {/* heading — above the image on phones, top of the right column on desktop */}
          <div className="lg:col-start-2 lg:row-start-1 lg:self-end">
            <p className="kick mb-4 lg:mb-6"><b>03</b>The full sensory range</p>
            <h2 id="senses-h" className="lg max-w-[12ch] !text-[clamp(1.75rem,3vw,3.2rem)]">
              Four senses. One <span className="ac">fused</span> signal.
            </h2>
            <p className="lede mt-4 max-lg:hidden [@media(max-height:860px)]:hidden">
              A person turning a bolt hears it seat, sees the tool, feels the torque in the wrist and the grip in the fingers. We capture all of it, together — so a model learns the whole act.
            </p>
          </div>

          {/* the render with the active sense drawn over it */}
          <div className="relative mx-auto aspect-[4/3] w-[min(100%,calc(34svh*4/3))] lg:col-start-1 lg:row-span-2 lg:row-start-1 lg:w-[min(100%,calc((100svh-150px)*4/3))] lg:self-center">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={asset("/renders/hand.webp")} alt="Render: a technician’s hand turns a cover bolt with a wrench, a motion sensor on the wrist" className="fade-edges absolute inset-0 h-full w-full mix-blend-lighten" />
            {a && <Overlay a={a} sense={s.key} />}
            <div className="vf" style={{ ["--vf-inset" as string]: "4%" }}><i /><i /><i /><i /></div>
            <div className="hud absolute left-[6%] top-[6%] flex gap-4"><span className="rec">Signal {s.n}</span><span className="dim max-sm:hidden">{s.channel}</span></div>
            <div className="hud tnum absolute right-[6%] top-[6%]"><span className="ac">{s.n}</span> / {String(n).padStart(2, "0")}</div>
          </div>

          {/* steps + copy */}
          <div className="lg:col-start-2 lg:row-start-2 lg:self-start">
            <ul className="m-0 list-none p-0 max-lg:grid max-lg:grid-cols-5 max-lg:gap-2" role="tablist" aria-label="Senses">
              {SENSES.map((x, i) => {
                const on = i === idx;
                return (
                  <li key={x.key} className="relative border-t border-[var(--line)] lg:last:border-b max-lg:border-t-2">
                    <button
                      role="tab"
                      aria-selected={on}
                      onClick={() => go(i)}
                      className="group flex w-full items-baseline gap-5 bg-transparent py-2.5 text-left max-lg:flex-col max-lg:gap-1 max-lg:pb-1 max-lg:pt-2.5"
                    >
                      <span className={`hud ${on ? "!text-[var(--accent)]" : "dim"}`}>{x.n}</span>
                      <span className={`md transition-colors duration-300 lg:!text-[clamp(1.25rem,1.8vw,1.75rem)] max-lg:!text-[12.5px] max-lg:!tracking-normal ${on ? "text-[var(--fg)]" : i < idx ? "text-[#6f6c66] group-hover:text-[var(--fg-2)]" : "text-[#4d4b46] group-hover:text-[var(--fg-2)]"}`}>{x.name}</span>
                    </button>
                    {/* progress: the active step fills as you scroll; on phones, finished steps stay filled */}
                    <span
                      aria-hidden
                      className={`absolute left-0 h-[2px] bg-[var(--accent)] lg:bottom-[-1px] max-lg:top-[-2px] ${i < idx ? "max-lg:opacity-60 lg:hidden" : ""}`}
                      style={{ width: `${(on ? sp : i < idx ? 1 : 0) * 100}%` }}
                    />
                  </li>
                );
              })}
            </ul>
            <div key={s.key} className="swap-in mt-5 min-h-[120px] lg:mt-6" aria-live="polite">
              <p className="text-[17px] leading-snug text-[var(--fg)] lg:text-[19px]">{s.title}</p>
              <p className="mt-2.5 max-w-[44ch] text-[14px] leading-relaxed text-fg-3 lg:mt-3 lg:text-[15px]">{s.body}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
