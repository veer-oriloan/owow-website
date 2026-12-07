"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

export type DrawingData = {
  w: number;
  h: number;
  layers: Record<string, string[]>;
  anchors: Record<string, [number, number]>;
};

const cache = new Map<string, Promise<DrawingData>>();
export function loadDrawing(name: string) {
  if (!cache.has(name)) cache.set(name, fetch(`/drawings/${name}.json`).then((r) => r.json()));
  return cache.get(name)!;
}

type Props = {
  name: string;
  /** highlight layers drawn in orange */
  highlight?: string[];
  /** force the draw state; undefined = draw when scrolled into view */
  play?: boolean;
  /** total time for the whole drawing to trace in */
  totalMs?: number;
  strokeWidth?: number;
  className?: string;
  /** extra SVG drawn on top, in the drawing's own coordinates */
  overlay?: (d: DrawingData) => ReactNode;
  onData?: (d: DrawingData) => void;
  onDrawn?: () => void;
  title?: string;
};

/**
 * A technical line drawing (traced from the Blender models) that plots itself
 * in, stroke by stroke, the first time it scrolls into view.
 */
export function Drawing({ name, highlight = [], play, totalMs = 2400, strokeWidth = 1.5, className = "", overlay, onData, onDrawn, title }: Props) {
  const [data, setData] = useState<DrawingData | null>(null);
  const [seen, setSeen] = useState(false);
  const ref = useRef<SVGSVGElement>(null);
  const cbs = useRef({ onData, onDrawn });
  useEffect(() => {
    cbs.current = { onData, onDrawn };
  });

  useEffect(() => {
    let alive = true;
    loadDrawing(name).then((d) => {
      if (!alive) return;
      setData(d);
      cbs.current.onData?.(d);
    });
    return () => { alive = false; };
  }, [name]);

  useEffect(() => {
    if (play !== undefined || !ref.current) return;
    const io = new IntersectionObserver((es) => es.some((e) => e.isIntersecting) && setSeen(true), { rootMargin: "0px 0px -12% 0px" });
    io.observe(ref.current);
    return () => io.disconnect();
  }, [play, data]);

  const drawn = !!data && (play ?? seen);

  useEffect(() => {
    if (!drawn) return;
    const t = setTimeout(() => cbs.current.onDrawn?.(), totalMs * 0.85);
    return () => clearTimeout(t);
  }, [drawn, totalMs]);

  if (!data) {
    return <svg ref={ref} className={`drawing ${className}`} viewBox="0 0 1000 750" aria-hidden />;
  }
  const main = data.layers.main ?? [];
  const dur = 900;
  const step = Math.max(0.3, (totalMs - dur) / Math.max(1, main.length));
  const extra = Object.keys(data.layers).filter((k) => k !== "main");

  return (
    <svg
      ref={ref}
      className={`drawing ${className}`}
      viewBox={`0 0 ${data.w} ${data.h}`}
      data-drawn={drawn}
      role={title ? "img" : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
      style={{ ["--sw" as string]: strokeWidth, ["--step" as string]: `${step}ms`, ["--dur" as string]: `${dur}ms` }}
    >
      <g className="ink">
        {main.map((d, i) => (
          <path key={i} d={d} pathLength={1} style={{ ["--i" as string]: i }} />
        ))}
      </g>
      {extra.map((k) => (
        <g key={k} className="hl" data-on={drawn && highlight.includes(k)}>
          {data.layers[k].map((d, j) => (
            <path key={j} d={d} pathLength={1} style={{ ["--j" as string]: j }} />
          ))}
        </g>
      ))}
      {overlay?.(data)}
    </svg>
  );
}
