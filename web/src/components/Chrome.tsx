"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import Lenis from "lenis";
import { Logo } from "./Logo";
import { LINKS, NAV, POSITIONING } from "@/lib/content";
import { setLenis } from "@/lib/scroll";

export const Arrow = () => (
  <svg viewBox="0 0 16 16" fill="none" aria-hidden>
    <path d="M2 8h11M9 4l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="square" />
  </svg>
);

/** Smooth scrolling + scroll-reveal for every `.rv` element. */
export function Behaviours() {
  const path = usePathname();
  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const lenis = reduced ? null : new Lenis({ lerp: 0.09, smoothWheel: true, autoRaf: true, anchors: { offset: -68 } });
    setLenis(lenis);
    return () => { setLenis(null); lenis?.destroy(); };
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
  const [solid, setSolid] = useState(false);
  useEffect(() => {
    const on = () => setSolid(window.scrollY > 40);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  return (
    <header className="nav" data-solid={solid}>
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
    <footer className="border-t border-[var(--line)]">
      <div className="wrap pb-10 pt-20">
        <div className="grid gap-12 md:grid-cols-[1.6fr_1fr_1fr_1fr]">
          <div className="flex flex-col gap-5">
            <Logo />
            <p className="max-w-[30ch] text-[15px] text-fg-3">{POSITIONING}</p>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="hud dim">Explore</span>
            <Link href="/#layer" className="text-fg-2 no-underline hover:text-fg">How it works</Link>
            <Link href="/#industries" className="text-fg-2 no-underline hover:text-fg">Industries</Link>
            <Link href="/about" className="text-fg-2 no-underline hover:text-fg">Our story</Link>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="hud dim">Partner with us</span>
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="text-fg-2 no-underline hover:text-fg">AI &amp; robotics teams</a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="text-fg-2 no-underline hover:text-fg">Collection partners</a>
          </div>
          <div className="flex flex-col gap-3 text-[14px]">
            <span className="hud dim">Base</span>
            <span className="text-fg-2">Palo Alto, CA</span>
          </div>
        </div>
        <p className="xl mt-24 select-none text-[#262624]" aria-hidden>
          From demonstration
          <br />
          to deployment<span className="text-[var(--accent)]">.</span>
        </p>
        <div className="mt-8 flex flex-wrap justify-between gap-4 border-t border-[var(--line)] pt-6">
          <span className="hud dim">© 2026 O’WOW</span>
          <span className="hud dim">All imagery is illustrative 3D, not capture footage</span>
        </div>
      </div>
    </footer>
  );
}
