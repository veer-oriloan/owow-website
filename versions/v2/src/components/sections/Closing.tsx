import { Logo } from "../Logo";
import { LINKS } from "@/lib/story";

const S = { fill: "none", stroke: "currentColor", strokeWidth: 1.2, vectorEffect: "non-scaling-stroke" as const };

const WHO = [
  {
    name: "Physical AI", sub: "Whole-body manipulation",
    icon: (
      <svg viewBox="0 0 48 48" className="h-12 w-12">
        <circle cx="18" cy="9" r="4" {...S} />
        <path d="M18 13v14l-5 15M18 27l5 15M18 18l12 4" {...S} />
        <rect x="30" y="18" width="9" height="9" {...S} stroke="var(--signal)" />
        <path d="M6 44h36" {...S} opacity=".4" />
      </svg>
    ),
  },
  {
    name: "World models", sub: "Physics, space, time",
    icon: (
      <svg viewBox="0 0 48 48" className="h-12 w-12">
        <circle cx="24" cy="24" r="15" {...S} />
        <ellipse cx="24" cy="24" rx="6" ry="15" {...S} />
        <path d="M9 24h30" {...S} />
        <ellipse cx="24" cy="24" rx="21" ry="7" {...S} stroke="var(--signal)" strokeDasharray="2 3" transform="rotate(-18 24 24)" />
      </svg>
    ),
  },
  {
    name: "Foundation models", sub: "Multimodal pre-training",
    icon: (
      <svg viewBox="0 0 48 48" className="h-12 w-12">
        <path d="M24 10l16 8-16 8-16-8z" {...S} stroke="var(--signal)" />
        <path d="M8 24l16 8 16-8M8 30l16 8 16-8" {...S} />
      </svg>
    ),
  },
  {
    name: "Audio / voice AI", sub: "Speech in the wild",
    icon: (
      <svg viewBox="0 0 48 48" className="h-12 w-12">
        {[6, 10, 14, 18, 22, 26, 30, 34, 38, 42].map((x, i) => {
          const h = [6, 10, 16, 22, 34, 24, 14, 18, 10, 6][i];
          return <path key={x} d={`M${x} ${24 - h / 2}v${h}`} {...S} stroke={i === 4 ? "var(--signal)" : "currentColor"} />;
        })}
      </svg>
    ),
  },
];

export function Closing() {
  return (
    <section aria-label="Who trains on it" className="relative z-10 bg-gradient-to-b from-transparent via-[rgba(23,24,27,0.85)] to-[var(--bg)] pt-[30vh]">
      <div className="mx-auto max-w-[1240px] px-5 md:px-[6vw] xl:px-0">
        <p className="eyebrow mb-4">( 04 ) Who trains on it</p>
        <h2 className="serif max-w-[760px] text-[36px] leading-[1.02] md:text-[58px]">
          Built for the teams teaching machines to work in the world.
        </h2>
        <div className="mt-16 grid grid-cols-1 border-t border-[var(--line)] sm:grid-cols-2 lg:grid-cols-4">
          {WHO.map((w) => (
            <div key={w.name} className="border-b border-[var(--line)] py-10 pr-6 sm:[&:nth-child(odd)]:border-r lg:border-r lg:pl-6 lg:first:pl-0 lg:last:border-r-0">
              <div className="text-ink-2">{w.icon}</div>
              <p className="mt-8 text-[22px] tracking-[-0.01em]">{w.name}</p>
              <p className="mt-1 text-[15px] text-muted">{w.sub}</p>
            </div>
          ))}
        </div>

        <div className="py-[22vh] text-center">
          <p className="eyebrow mb-6">For model builders</p>
          <p className="serif mx-auto max-w-[900px] text-[38px] leading-[1.04] md:text-[66px]">
            Bring us the model, the tasks it must perform, and the limitations holding it back.
          </p>
          <div className="mt-12 flex flex-wrap justify-center gap-3">
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-signal">
              Talk to a founder <span aria-hidden>→</span>
            </a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-ghost">
              Join as a collection partner
            </a>
          </div>
        </div>
      </div>

      <footer className="border-t border-[var(--line)]">
        <div className="mx-auto flex max-w-[1240px] flex-col gap-6 px-5 py-10 md:flex-row md:items-center md:justify-between md:px-[6vw] xl:px-0">
          <Logo />
          <p className="text-[14px] text-muted">Teaching machines to see the world, one place at a time.</p>
          <p className="mono text-muted">Palo Alto, CA — © 2026 O’WOW</p>
        </div>
      </footer>
    </section>
  );
}
