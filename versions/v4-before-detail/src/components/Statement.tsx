"use client";

import { seg, useProgress } from "@/lib/useProgress";

/** A sentence that lights up word by word as it scrolls through the screen. Words wrapped in *…* turn orange. */
export function Statement({ text, kicker }: { text: string; kicker?: string }) {
  const [ref, p] = useProgress<HTMLDivElement>("pass");
  const words = text.split(" ");
  const k = seg(p, 0.18, 0.62) * words.length;
  return (
    <div ref={ref} className="wrap py-[clamp(110px,16vw,220px)]">
      {kicker && <p className="kick mb-10"><b>●</b>{kicker}</p>}
      <p className="lg max-w-[22ch] !font-[560]" aria-label={text.replace(/\*/g, "")}>
        {words.map((w, i) => {
          const hot = w.startsWith("*");
          const clean = w.replace(/\*/g, "");
          const o = Math.min(1, Math.max(0.12, k - i));
          return (
            <span key={i} aria-hidden style={{ opacity: o, color: hot && o > 0.5 ? "var(--accent)" : undefined, transition: "color .4s" }}>
              {clean}{" "}
            </span>
          );
        })}
      </p>
    </div>
  );
}
