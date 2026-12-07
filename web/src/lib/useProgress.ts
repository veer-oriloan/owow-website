"use client";

import { useEffect, useRef, useState, type RefObject } from "react";

/**
 * Scroll progress through an element, 0..1.
 * mode "pin": 0 when its top reaches the viewport top, 1 when its bottom reaches the viewport bottom
 *             (for sticky, pinned sections taller than the screen).
 * mode "pass": 0 when its top enters at the bottom of the screen, 1 when its bottom leaves at the top.
 */
export function useProgress<T extends HTMLElement>(mode: "pin" | "pass" = "pin"): [RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [p, setP] = useState(0);
  useEffect(() => {
    let raf = 0;
    let last = -1;
    const tick = () => {
      const el = ref.current;
      if (el) {
        const r = el.getBoundingClientRect();
        const vh = window.innerHeight;
        const v = mode === "pin" ? -r.top / Math.max(1, r.height - vh) : (vh - r.top) / (r.height + vh);
        const c = Math.min(1, Math.max(0, v));
        if (Math.abs(c - last) > 0.0005) { last = c; setP(c); }
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [mode]);
  return [ref, p];
}

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const seg = (p: number, a: number, b: number) => clamp((p - a) / (b - a));
export const smooth = (t: number) => t * t * (3 - 2 * t);
