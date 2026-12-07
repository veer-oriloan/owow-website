"use client";

import { useEffect, useRef, useState } from "react";
import { Drawing } from "./Drawing";
import { STORY } from "@/lib/content";

const HIGHLIGHT: Record<string, string[]> = {
  worker: ["headcam", "imu", "task"],
  hand: ["bolt", "wrench", "imu", "hand"],
  deploy: ["robot"],
};

/**
 * The story, chapter by chapter. On wide screens a sticky stage redraws the
 * chapter's technical drawing as it comes into focus; on phones each chapter
 * carries its own drawing inline.
 */
export function StoryScroller() {
  const [active, setActive] = useState(0);
  const refs = useRef<(HTMLElement | null)[]>([]);

  useEffect(() => {
    const io = new IntersectionObserver(
      (es) => {
        es.forEach((e) => {
          if (e.isIntersecting) setActive(Number((e.target as HTMLElement).dataset.i));
        });
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    refs.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-16">
      <div>
        {STORY.map((c, i) => (
          <article
            key={c.n}
            ref={(el) => { refs.current[i] = el; }}
            data-i={i}
            className="flex min-h-[auto] flex-col justify-center gap-6 py-14 lg:min-h-[88vh] lg:py-0"
          >
            <div className="flex items-center gap-4">
              <span className={`mono transition-colors duration-500 ${active === i ? "text-[var(--accent)]" : "text-[var(--fg-3)]"}`}>{c.n}</span>
              <span className="h-px w-10 bg-[var(--line-2)]" />
              <span className="mono muted">{c.kicker}</span>
            </div>
            <h2 className={`h2 transition-opacity duration-700 ${active === i ? "opacity-100" : "lg:opacity-35"}`}>{c.title}</h2>
            <p className={`lede transition-opacity duration-700 ${active === i ? "opacity-100" : "lg:opacity-35"}`}>{c.body}</p>
            {/* phones: drawing inline */}
            <div className="stage dots relative mt-4 aspect-[4/3] lg:hidden">
              <div className="absolute inset-[8%]">
                <Drawing name={c.drawing} totalMs={2400} strokeWidth={1.5} highlight={HIGHLIGHT[c.drawing] ?? []} />
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* wide screens: one sticky stage */}
      <div className="hidden lg:block">
        <div className="stage dots sticky top-[104px] h-[calc(100svh-136px)]">
          <div className="stage-meta left-6 top-5">Chapter {STORY[active].n} · {STORY[active].kicker}</div>
          <ol className="stage-meta bottom-5 left-6 m-0 list-none gap-3 p-0">
            {STORY.map((c, i) => (
              <li key={c.n} className={`transition-colors ${i === active ? "text-[var(--accent)]" : ""}`}>{c.n}</li>
            ))}
          </ol>
          <div className="stage-meta bottom-5 right-6">Illustrative</div>
          {STORY.map((c, i) => (
            <div key={c.n} className="absolute inset-[11%_7%_10%_7%] transition-opacity duration-700" style={{ opacity: i === active ? 1 : 0 }} aria-hidden={i !== active}>
              <Drawing name={c.drawing} play={i === active} totalMs={2400} strokeWidth={1.5} highlight={HIGHLIGHT[c.drawing] ?? []} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
