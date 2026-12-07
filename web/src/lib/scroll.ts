"use client";

import type Lenis from "lenis";

/** The page's smooth-scroll instance (set by <Behaviours/>), so components can scroll programmatically. */
let lenis: Lenis | null = null;
export const setLenis = (l: Lenis | null) => { lenis = l; };

export function scrollToY(y: number) {
  if (lenis) { lenis.scrollTo(y, { duration: 1.1 }); return; }
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: y, behavior: reduced ? "auto" : "smooth" });
}
