"use client";

import { useEffect, useRef, useState } from "react";
import { STORY } from "@/lib/content";

/** The story as a film: chapters scroll over full-bleed renders that crossfade behind them. */
export function StoryFilm() {
  const [active, setActive] = useState(0);
  const refs = useRef<(HTMLElement | null)[]>([]);

  useEffect(() => {
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.isIntersecting && setActive(Number((e.target as HTMLElement).dataset.i))),
      { rootMargin: "-45% 0px -45% 0px" },
    );
    refs.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <div className="relative">
      {/* the backdrop */}
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        {STORY.map((c, i) => (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            key={c.n}
            src={c.image}
            alt=""
            loading={i ? "lazy" : "eager"}
            className="absolute inset-0 h-full w-full object-cover transition-[opacity,transform] duration-[1.2s] ease-[var(--ease)]"
            style={{ opacity: i === active ? 1 : 0, transform: `scale(${i === active ? 1 : 1.06})`, objectPosition: "68% 50%" }}
          />
        ))}
        <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(15,15,14,.95)_0%,rgba(15,15,14,.7)_38%,rgba(15,15,14,.1)_75%)] max-md:bg-[linear-gradient(0deg,rgba(15,15,14,.96)_10%,rgba(15,15,14,.55)_60%,rgba(15,15,14,.35)_100%)]" />
        <div className="vf hidden md:block" style={{ ["--vf-inset" as string]: "92px 28px 28px 28px" }}><i /><i /><i /><i /></div>
        <div className="hud absolute bottom-8 right-[var(--pad)] hidden gap-3 md:flex">
          {STORY.map((c, i) => <span key={c.n} className={i === active ? "!text-[var(--accent)]" : "dim"}>{c.n}</span>)}
        </div>
      </div>
      {/* the chapters, scrolling over it */}
      <div className="relative -mt-[100svh]">
        {STORY.map((c, i) => (
          <article key={c.n} ref={(el) => { refs.current[i] = el; }} data-i={i} className="wrap flex min-h-[100svh] flex-col justify-end pb-[14vh] md:justify-center md:pb-0">
            <p className="kick mb-8 max-w-[420px]"><b>{c.n}</b>{c.kicker}</p>
            <h2 className="lg max-w-[13ch] transition-opacity duration-700" style={{ opacity: i === active ? 1 : 0.25 }}>{c.title}</h2>
            <p className="lede mt-6 transition-opacity duration-700" style={{ opacity: i === active ? 1 : 0.25 }}>{c.body}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
