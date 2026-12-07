"use client";

import { useEffect, useRef, useState } from "react";
import { INDUSTRIES } from "@/lib/content";
import { useProgress } from "@/lib/useProgress";
import { asset } from "@/lib/asset";

/** Six workplaces as a pinned, horizontally scrolling reel of studio renders. */
export function IndustryReel() {
  const [ref, p] = useProgress<HTMLElement>("pin");
  const track = useRef<HTMLDivElement>(null);
  const [dist, setDist] = useState(0);

  useEffect(() => {
    const m = () => {
      const t = track.current;
      if (t) setDist(Math.max(0, t.scrollWidth - window.innerWidth));
    };
    m();
    const ro = new ResizeObserver(m);
    if (track.current) ro.observe(track.current);
    window.addEventListener("resize", m);
    return () => { ro.disconnect(); window.removeEventListener("resize", m); };
  }, []);

  const active = Math.min(INDUSTRIES.length - 1, Math.round(p * (INDUSTRIES.length - 1)));

  return (
    <section ref={ref} id="industries" className="relative" style={{ height: `calc(100svh + ${dist}px)` }} aria-labelledby="ind-h">
      <div className="sticky top-0 flex h-[100svh] flex-col justify-center overflow-hidden">
        <div className="wrap mb-8 flex w-full items-end justify-between gap-6 pt-16">
          <div>
            <p className="kick mb-6 w-[min(460px,70vw)]"><b>04</b>Where robots clock in</p>
            <h2 id="ind-h" className="lg">Real places. <span className="outline">Real work.</span></h2>
          </div>
          <div className="hud hidden text-right md:block">
            <span className="text-[var(--fg)] tnum">{String(active + 1).padStart(2, "0")}</span> / {String(INDUSTRIES.length).padStart(2, "0")}
            <div className="mt-3 h-px w-40 bg-[var(--line-2)]"><div className="h-px bg-[var(--accent)]" style={{ width: `${p * 100}%` }} /></div>
          </div>
        </div>
        <div ref={track} className="flex w-max gap-5 pl-[var(--pad)] pr-[var(--pad)] will-change-transform" style={{ transform: `translate3d(${-p * dist}px,0,0)` }}>
          {INDUSTRIES.map((e) => (
            <article key={e.key} className="group relative w-[min(78vw,760px)] shrink-0">
              <div className="relative aspect-[16/11] overflow-hidden bg-[var(--bg-2)]">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={asset(`/renders/env/${e.key}.webp`)} alt={`Studio render: ${e.name.toLowerCase()} scene`} loading="lazy" className="h-full w-full object-cover transition-transform duration-[1.2s] ease-[var(--ease)] group-hover:scale-[1.03]" />
                <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[rgba(15,15,14,.85)] via-transparent to-transparent" />
                <div className="vf" style={{ ["--vf-inset" as string]: "16px" }}><i /><i /><i /><i /></div>
                <span className="hud absolute left-6 top-5">{e.plate} · {e.name}</span>
              </div>
              <div className="mt-4 flex flex-col gap-3 md:absolute md:inset-x-6 md:bottom-6 md:mt-0 md:gap-4">
                <h3 className="md max-w-[22ch] max-md:!text-[19px]">{e.title}</h3>
                <div className="flex flex-wrap gap-2">
                  {e.tasks.map((t) => <span key={t} className="chip !border-[rgba(255,255,255,.25)] !bg-[rgba(15,15,14,.5)]">{t}</span>)}
                </div>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
