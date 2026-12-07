"use client";

import { useEffect, useState } from "react";
import { seg, useProgress } from "@/lib/useProgress";
import { asset } from "@/lib/asset";

type A = Record<string, [number, number]>;

/** Jittery live readout for an IMU. */
function Readout({ seed }: { seed: number }) {
  const [v, setV] = useState([0, 0, 0]);
  useEffect(() => {
    const id = setInterval(() => {
      const t = performance.now() / 1000 + seed;
      setV([Math.sin(t * 2.1) * 0.42, Math.cos(t * 1.7) * 0.18 - 0.06, Math.sin(t * 3.3 + 1) * 0.9 + 9.81]);
    }, 90);
    return () => clearInterval(id);
  }, [seed]);
  return <>{v.map((x, i) => <span key={i} className="tnum block">{["ax", "ay", "az"][i]} {x >= 0 ? "+" : ""}{x.toFixed(2)}</span>)}</>;
}

/**
 * What the hands see: a render from inside the worker's head camera, with the
 * capture overlays (tracked objects, hand keypoints, wrist IMUs) coming on as it scrolls.
 */
export function PovHud() {
  const [ref, p] = useProgress<HTMLElement>("pin");
  const [a, setA] = useState<A | null>(null);
  useEffect(() => { fetch(asset("/renders/pov.json")).then((r) => r.json()).then(setA).catch(() => {}); }, []);
  const s1 = seg(p, 0.12, 0.3), s2 = seg(p, 0.3, 0.48), s3 = seg(p, 0.48, 0.66);
  const at = (k: string) => (a?.[k] ? { left: `${a[k][0] * 100}%`, top: `${a[k][1] * 100}%` } : { display: "none" });

  return (
    <section ref={ref} id="capture" className="relative h-[260svh]" aria-labelledby="pov-h">
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        {/* box at the render's exact 16:9 ratio, covering the viewport, so overlays line up */}
        <div className="absolute left-1/2 top-1/2 h-[max(100svh,56.25vw)] w-[max(100vw,177.78svh)] max-md:top-[24%] max-md:h-[62svh] max-md:w-[110svh]" style={{ transform: `translate(-50%,-50%) scale(${1.08 - p * 0.08})` }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={asset("/renders/pov.webp")} alt="Render from the head-mounted camera: a technician’s hands unbolting a gearbox cover with a wrench, sensors on both wrists" className="h-full w-full" />
          {/* overlays live in the image's own coordinate space */}
          <div className="absolute inset-0">
            {/* tracked objects */}
            <div className="track" style={{ ...at("gearbox"), width: "17%", height: "24%", transform: "translate(-50%,-50%)", opacity: s1 }}>
              <span>Gearbox · 6DoF · tracked</span>
            </div>
            <div className="track track-below" style={{ ...at("tool_head"), width: "7%", height: "10%", transform: "translate(-50%,-50%)", opacity: s1 }}>
              <span>Tool · wrench</span>
            </div>
            {/* hand keypoints */}
            {["hand_l", "hand_r", "index_l", "index_r"].map((k, i) => (
              <span key={k} className="absolute h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-[var(--accent)] bg-[rgba(255,90,31,.35)]" style={{ ...at(k), opacity: s2, transitionDelay: `${i * 60}ms` }} />
            ))}
            {/* wrist IMUs */}
            {["imu_l", "imu_r"].map((k, i) => (
              <div key={k} className="absolute" style={{ ...at(k), opacity: s3 }}>
                <span className="absolute h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 bg-[var(--accent)]" />
                <div className={`hud absolute top-3 w-[112px] max-md:hidden border-l border-[var(--accent)] bg-[rgba(15,15,14,.7)] px-2 py-1 !text-[10px] leading-[1.45] ${i ? "left-3" : "right-3 text-right border-l-0 border-r"}`}>
                  <span className="block text-[var(--accent)]">IMU · {i ? "right" : "left"} wrist</span>
                  <Readout seed={i * 3} />
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(90deg,rgba(15,15,14,.92)_0%,rgba(15,15,14,.5)_38%,rgba(15,15,14,0)_62%)] max-md:bg-[linear-gradient(0deg,rgba(15,15,14,.95)_0%,rgba(15,15,14,.3)_55%,rgba(15,15,14,.4)_100%)]" />
        <div className="pointer-events-none absolute inset-x-0 top-0 h-32 bg-gradient-to-b from-[var(--bg)] to-transparent" />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-32 bg-gradient-to-t from-[var(--bg)] to-transparent" />
        <div className="vf hidden md:block" style={{ ["--vf-inset" as string]: "96px 28px 40px 28px" }}><i /><i /><i /><i /></div>
        <div className="hud absolute right-[var(--pad)] top-[104px] hidden gap-5 md:flex">
          <span className="rec">Egocentric · head cam</span>
          <span className="dim">FOV 108°</span>
        </div>

        <div className="wrap relative flex h-full flex-col justify-end pb-[12vh] md:justify-center md:pb-0">
          <p className="kick mb-8 max-w-[460px]"><b>01</b>The demonstration</p>
          <h2 id="pov-h" className="lg max-w-[9ch]">See what the hands see.</h2>
          <p className="lede mt-6 max-w-[42ch]">
            A head camera records the work from the worker’s own point of view. Tools and parts are tracked in 3D, hands are keypointed, and sensors on both wrists log every turn — all on one clock.
          </p>
          <div className="mt-8 flex flex-wrap gap-2">
            {[["Tracked objects", s1], ["Hand keypoints", s2], ["Wrist IMUs", s3]].map(([l, v]) => (
              <span key={l as string} className="chip transition-colors" style={{ borderColor: (v as number) > 0.5 ? "var(--accent)" : undefined, color: (v as number) > 0.5 ? "var(--fg)" : undefined }}>
                {(v as number) > 0.5 ? "● " : "○ "}{l as string}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
