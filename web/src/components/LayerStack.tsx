"use client";

import { seg, smooth, useProgress } from "@/lib/useProgress";
import { asset } from "@/lib/asset";

const LAYERS = [
  {
    n: "01", name: "Demonstration", title: "Captured from people doing the work.",
    body: "We start from where your model fails, design the collection around those gaps, and capture real people doing real tasks in real workplaces.",
  },
  {
    n: "02", name: "Data", title: "Structured, synced, verified in layers.",
    body: "Video, depth, audio, motion and grip on one clock — labelled, packaged the way you train, and checked in layers before it reaches you.",
  },
  {
    n: "03", name: "Deployment", title: "Evaluated where the robot will work.",
    body: "Continuous evaluation against the tasks the robot must perform, in the places it will actually be deployed.",
  },
];

function Tracks() {
  const rows = [0, 1, 2, 3, 4];
  return (
    <svg viewBox="0 0 400 250" className="absolute inset-[10%] h-[80%] w-[80%]" aria-hidden>
      {rows.map((r) => {
        let d = "";
        for (let x = 0; x <= 400; x += 5) {
          const t = x / 400;
          const y = 26 + r * 48 + Math.sin(t * (9 + r * 5) + r) * (6 + (r % 2) * 6) * Math.sin(t * 3 + r * 0.7);
          d += `${x ? "L" : "M"}${x} ${y.toFixed(1)}`;
        }
        return <path key={r} d={d} fill="none" stroke={r === 2 ? "#ff5a1f" : "rgba(242,239,232,.55)"} strokeWidth="2" />;
      })}
      <line x1="250" x2="250" y1="0" y2="250" stroke="#ff5a1f" strokeWidth="1.5" strokeDasharray="4 5" />
    </svg>
  );
}

export function LayerStack() {
  const [ref, p] = useProgress<HTMLElement>("pin");
  const open = smooth(seg(p, 0.05, 0.3));
  const active = p < 0.42 ? 0 : p < 0.7 ? 1 : 2;
  const z = [-180 * open, 0, 180 * open];

  return (
    <section ref={ref} id="layer" className="relative h-[320svh]" aria-labelledby="layer-h">
      <div className="sticky top-0 flex h-[100svh] items-center overflow-hidden">
        <div className="wrap grid w-full items-center gap-6 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
          <div className="relative z-10 pt-20 lg:pt-0">
            <p className="kick mb-8"><b>02</b>How it works</p>
            <h2 id="layer-h" className="lg max-w-[10ch]">The data and deployment layer.</h2>
            <ol className="m-0 mt-10 list-none p-0">
              {LAYERS.map((l, i) => (
                <li key={l.n} className="border-t border-[var(--line)] py-4 transition-opacity duration-500" style={{ opacity: i === active ? 1 : 0.38 }}>
                  <div className="flex items-baseline gap-4">
                    <span className={`hud ${i === active ? "!text-[var(--accent)]" : "dim"}`}>{l.n}</span>
                    <span className="md !text-[22px]">{l.name}</span>
                    <span className="hidden text-[15px] text-fg-2 sm:inline">— {l.title}</span>
                  </div>
                  <div className="grid transition-[grid-template-rows] duration-500" style={{ gridTemplateRows: i === active ? "1fr" : "0fr" }}>
                    <p className="overflow-hidden pl-[42px] text-[15px] leading-relaxed text-fg-3">
                      <span className="block pt-2">{l.body}</span>
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div className="stack3d relative h-[46svh] lg:h-[78svh]" aria-hidden>
            {[0, 1, 2].map((i) => (
              <div
                key={i}
                className="plane"
                data-on={i === active}
                style={{ transform: `translate(-50%,-50%) rotateX(58deg) rotateZ(-38deg) translateZ(${z[i]}px)`, zIndex: i }}
              >
                {i === 0 && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={asset("/renders/pov.webp")} alt="" className="absolute inset-[6%] h-[88%] w-[88%] object-cover opacity-80" />
                )}
                {i === 1 && <Tracks />}
                {i === 2 && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={asset("/renders/hero/robot_47.webp")} alt="" className="absolute inset-[6%] h-[88%] w-[88%] object-cover opacity-85" />
                )}
                <span className="hud absolute left-[4%] top-[3%] !text-[10px]" style={{ color: i === active ? "var(--accent)" : undefined }}>
                  L{i + 1} · {LAYERS[i].name}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
