"use client";

import { useEffect, useRef, useState } from "react";
import Lenis from "lenis";
import { loadShapes } from "@/lib/shapesClient";
import { Stage } from "@/lib/stage";
import { Director } from "@/lib/director";
import { STOPS } from "@/lib/story";

/** Fixed layers: WebGL canvas, callouts, sensor overlays, HUD and loader. */
export function Experience() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [progress, setProgress] = useState(0);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stage: Stage | null = null;
    let lenis: Lenis | null = null;
    let cancelled = false;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const small = window.innerWidth < 768;
    const N = small ? 60000 : 140000;

    (async () => {
      try {
        const shapes = await loadShapes(N, (p) => !cancelled && setProgress(p));
        if (cancelled || !canvasRef.current) return;
        stage = new Stage(canvasRef.current, shapes, N);
        stage.reducedMotion = reduced;
        const director = new Director(stage);
        stage.onTick = (t) => director.tick(t);
        if (process.env.NODE_ENV !== "production") (window as unknown as { __owow: unknown }).__owow = { stage, director };
        const onResize = () => director.collect();
        window.addEventListener("resize", onResize);
        stage.start();
        if (!reduced) lenis = new Lenis({ lerp: 0.085, smoothWheel: true, autoRaf: true });
        setReady(true);
        (stage as Stage & { _cleanup?: () => void })._cleanup = () => window.removeEventListener("resize", onResize);
      } catch (err) {
        console.error(err);
        setFailed(true);
      }
    })();

    return () => {
      cancelled = true;
      (stage as (Stage & { _cleanup?: () => void }) | null)?._cleanup?.();
      stage?.dispose();
      lenis?.destroy();
    };
  }, []);

  return (
    <>
      <canvas ref={canvasRef} className="fixed inset-0 z-0 h-[100lvh] w-full" aria-hidden />

      {/* callout leader lines + dots (any stop) */}
      <svg className="pointer-events-none fixed inset-0 z-20 h-full w-full" aria-hidden>
        {STOPS.flatMap((s, i) =>
          (s.callouts ?? []).map((_, k) => (
            <g key={`${i}:${k}`}>
              <line data-callout-line={`${i}:${k}`} stroke="var(--signal)" strokeWidth="1" style={{ opacity: 0 }} />
              <circle data-callout-dot={`${i}:${k}`} r="3.5" fill="var(--signal)" style={{ opacity: 0 }} />
            </g>
          )),
        )}
      </svg>
      {STOPS.flatMap((s, i) =>
        (s.callouts ?? []).map((c, k) => (
          <div
            key={`${i}:${k}`}
            data-callout={`${i}:${k}`}
            className="pointer-events-none fixed left-0 top-0 z-20 hidden border-l border-[var(--signal)] bg-[var(--surface)] py-1 pl-3 pr-4 backdrop-blur-sm md:block"
            style={{ opacity: 0 }}
          >
            <div className="mono text-[var(--signal)]">{c.label}</div>
            {c.sub && <div className="mt-[2px] text-[13px] text-ink-2">{c.sub}</div>}
          </div>
        )),
      )}

      {/* sensor overlays for the Senses section */}
      <svg id="ov-root" className="pointer-events-none fixed inset-0 z-20 h-full w-full" style={{ opacity: 0 }} aria-hidden>
        <g style={{ opacity: 0 }}>
          <path id="ov-bbox" fill="none" stroke="var(--signal)" strokeWidth="1.5" />
          <text id="ov-bbox-label" fill="var(--signal)" fontSize="11" letterSpacing="1.2" fontFamily="var(--font-geist-mono)">
            TOOL / WRENCH — TRACKED
          </text>
        </g>
        <g id="ov-axes" style={{ opacity: 0 }} fontFamily="var(--font-geist-mono)" fontSize="11">
          <line stroke="var(--signal)" strokeWidth="1.5" />
          <line stroke="var(--ink)" strokeWidth="1.5" />
          <line stroke="var(--cold)" strokeWidth="1.5" />
          <text fill="var(--signal)">X</text>
          <text fill="var(--ink)">Y</text>
          <text fill="var(--cold)">Z</text>
        </g>
        <g id="ov-rings" style={{ opacity: 0 }}>
          {[0, 1, 2, 3].map((k) => (
            <circle key={k} fill="none" stroke="var(--signal)" strokeWidth="1.2" />
          ))}
        </g>
        <g style={{ opacity: 0 }}>
          <path id="ov-arc" fill="none" stroke="var(--signal)" strokeWidth="1.5" strokeDasharray="2 5" />
          <path id="ov-arc2" fill="none" stroke="var(--ink-2)" strokeWidth="1" strokeDasharray="2 5" />
          <circle id="ov-arc-dot" r="5" fill="var(--signal)" />
        </g>
        <g id="ov-tips" style={{ opacity: 0 }}>
          {[0, 1, 2, 3, 4].map((k) => (
            <circle key={k} fill="var(--signal-dim)" stroke="var(--signal)" strokeWidth="1" />
          ))}
        </g>
      </svg>

      {/* HUD */}
      <div id="hud" className="pointer-events-none fixed inset-x-0 bottom-0 z-30 hidden px-[6vw] pb-5 md:block" aria-hidden>
        <div className="flex items-end justify-between">
          <div className="mono flex items-center gap-3 text-muted">
            <span className="rec-dot inline-block h-[7px] w-[7px] rounded-full bg-[var(--signal)]" />
            <span id="hud-fig">Fig. 01 — {STOPS[0].fig}</span>
          </div>
          <div className="mono flex items-center gap-5 text-muted">
            <span id="hud-section">01 Capture</span>
            <span id="hud-count" className="text-ink-2">01 / {STOPS.length}</span>
          </div>
        </div>
        <div className="mt-3 h-px w-full bg-[var(--line)]">
          <div id="hud-bar" className="h-px origin-left bg-[var(--ink-2)]" style={{ transform: "scaleX(0)" }} />
        </div>
      </div>

      {/* loader */}
      <div
        className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center bg-[var(--bg)] transition-opacity duration-1000"
        style={{ opacity: ready ? 0 : 1 }}
        aria-hidden={ready}
      >
        <div className="w-[220px]">
          <div className="mono flex justify-between text-muted">
            <span>{failed ? "3D unavailable" : "Calibrating sensors"}</span>
            <span className="text-ink-2">{Math.round(progress * 100)}%</span>
          </div>
          <div className="mt-3 h-px bg-[var(--line)]">
            <div className="h-px bg-[var(--signal)]" style={{ transform: `scaleX(${progress})`, transformOrigin: "left" }} />
          </div>
        </div>
      </div>
    </>
  );
}
