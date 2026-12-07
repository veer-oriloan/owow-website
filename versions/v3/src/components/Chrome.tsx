"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect } from "react";
import Lenis from "lenis";
import { Logo } from "./Logo";
import { LINKS, NAV, POSITIONING } from "@/lib/content";

export const Arrow = () => (
  <svg viewBox="0 0 16 16" fill="none" aria-hidden>
    <path d="M2 8h11M9 4l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/** Smooth scrolling + scroll-reveal for every `.rv` element. */
export function Behaviours() {
  const path = usePathname();
  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const lenis = reduced ? null : new Lenis({ lerp: 0.1, smoothWheel: true, autoRaf: true, anchors: { offset: -88 } });
    return () => lenis?.destroy();
  }, []);
  useEffect(() => {
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.isIntersecting && (e.target.setAttribute("data-in", ""), io.unobserve(e.target))),
      { rootMargin: "0px 0px -8% 0px" },
    );
    document.querySelectorAll(".rv:not([data-in])").forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [path]);
  return null;
}

export function Nav() {
  const path = usePathname();
  return (
    <header className="nav">
      <div className="nav-in">
        <Link href="/" aria-label="O’WOW home" className="no-underline"><Logo /></Link>
        <nav className="nav-links" aria-label="Primary">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} aria-current={path === n.href ? "page" : undefined}>{n.label}</Link>
          ))}
        </nav>
        <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-primary btn-sm ml-auto">Partner with us</a>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="wrap pb-12">
      <div className="border-t border-[var(--line)] pt-16">
        <p className="h2 max-w-[16ch]">From demonstration to <em>deployment.</em></p>
        <div className="mt-16 grid gap-10 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div className="flex flex-col gap-4">
            <Logo />
            <p className="max-w-[32ch] text-[14px] text-fg-3">{POSITIONING}</p>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="mono muted">Explore</span>
            <Link href="/#how" className="text-fg-2 no-underline hover:text-fg">How it works</Link>
            <Link href="/#industries" className="text-fg-2 no-underline hover:text-fg">Industries</Link>
            <Link href="/about" className="text-fg-2 no-underline hover:text-fg">Our story</Link>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="mono muted">Partner with us</span>
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="text-fg-2 no-underline hover:text-fg">AI &amp; robotics teams</a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="text-fg-2 no-underline hover:text-fg">Collection partners</a>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="mono muted">Base</span>
            <span className="text-fg-2">Palo Alto, CA</span>
          </div>
        </div>
        <div className="mt-16 flex flex-wrap justify-between gap-4 border-t border-[var(--line)] pt-6">
          <span className="mono muted">© 2026 O’WOW</span>
          <span className="mono muted">All drawings are illustrative reconstructions</span>
        </div>
      </div>
    </footer>
  );
}
