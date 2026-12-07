import { Words } from "../Words";
import { SECTIONS, sectionHeight } from "@/lib/story";

const sec = SECTIONS[1];

const SENSES = [
  {
    key: "sound", n: "01", name: "Sound",
    title: "Speech, prosody, code-switching, disfluencies.",
    body: "And the sound of the work itself: a ratchet catching, a bolt seating, a tool slipping.",
  },
  {
    key: "sight", n: "02", name: "Sight",
    title: "Egocentric hand–object manipulation, 6DoF pose, depth.",
    body: "What the hands see, where the tool is in space, and how far everything sits from the lens.",
  },
  {
    key: "motion", n: "03", name: "Motion",
    title: "Moving through space — joint physics and navigation.",
    body: "How a wrist turns under load. How a body crosses a room to reach the next task.",
  },
  {
    key: "touch", n: "04", name: "Touch",
    title: "Grip, force, care.",
    body: "The part of the task that can’t be learned from pixels alone.",
  },
] as const;

/** Deterministic pseudo-signal for the fused timeline tracks. */
function track(kind: number, w = 600, h = 26) {
  let d = "";
  for (let x = 0; x <= w; x += 3) {
    const t = x / w;
    let y: number;
    if (kind === 0) y = Math.sin(t * 90) * Math.sin(t * 7.3) * Math.abs(Math.sin(t * 2.1 + 1)) * 0.9;
    else if (kind === 1) y = Math.round(Math.sin(t * 11) * 2 + Math.sin(t * 29)) / 3;
    else if (kind === 2) y = Math.sin(t * 9 + 0.5) * 0.7 + Math.sin(t * 23) * 0.15;
    else y = Math.max(0, Math.sin(t * 14 - 1)) * 0.9 - 0.45;
    d += `${x ? "L" : "M"}${x},${(h / 2 - y * (h / 2 - 2)).toFixed(1)}`;
  }
  return d;
}

export function Senses() {
  return (
    <section id="senses" aria-label="Four senses, one fused signal" className="relative" style={{ height: sectionHeight(sec.count) }}>
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <div className="grid-bg pointer-events-none absolute inset-0" aria-hidden />

        {/* section title */}
        <div className="absolute left-5 top-[96px] md:left-auto md:right-[6vw] md:top-[13vh] md:w-[min(430px,34vw)]">
          <p className="eyebrow mb-4">( 02 ) The full sensory range</p>
          <h2 className="serif text-[36px] leading-[1.0] md:text-[clamp(36px,3.2vw,46px)]">
            Four senses.
            <br />
            <span className="text-ink-2">One fused signal.</span>
          </h2>
        </div>

        {/* per-sense copy */}
        {SENSES.map((s, k) => (
          <div
            key={s.key}
            data-stop={sec.start + k}
            className="scrim absolute inset-x-5 bottom-[13vh] md:inset-x-auto md:bottom-auto md:right-[6vw] md:top-[54%] md:w-[min(430px,34vw)] md:-translate-y-1/2"
          >
            <p className="mono mb-5 text-[var(--signal)]">
              Signal {s.n} — {s.name}
            </p>
            <p className="serif text-[28px] leading-[1.1] md:text-[38px]">
              <Words text={s.title} />
            </p>
            <p className="mt-5 text-[15px] leading-relaxed text-ink-2">{s.body}</p>
          </div>
        ))}
        <div
          data-stop={sec.start + 4}
          className="scrim absolute inset-x-5 bottom-[13vh] md:inset-x-auto md:bottom-auto md:right-[6vw] md:top-[54%] md:w-[min(430px,34vw)] md:-translate-y-1/2"
        >
          <p className="mono mb-5 text-[var(--signal)]">Signals 01–04 — Fused</p>
          <p className="serif text-[28px] leading-[1.1] md:text-[38px]">
            <Words text="Captured together. Structured together. Verified in layers." />
          </p>
          <p className="mt-5 text-[15px] leading-relaxed text-ink-2">
            So a model learns the whole act — what was seen, heard, moved and felt — not a slice of it.
          </p>
        </div>

        {/* signal matrix (bill-of-materials style) */}
        <div className="tick-corners absolute bottom-[6vh] left-[6vw] hidden w-[280px] border border-[var(--line)] bg-[var(--surface)] backdrop-blur-sm md:block">
          <div className="mono flex justify-between border-b border-[var(--line)] px-3 py-2 text-muted">
            <span>Signal matrix</span>
            <span>04 ch</span>
          </div>
          {SENSES.map((s) => (
            <div key={s.key} data-sense-row={s.key} data-active="false" className="mono flex justify-between px-3 py-[7px] text-muted">
              <span>
                {s.n}&nbsp;&nbsp;{s.name}
              </span>
              <span className="status"><span className="s-off">Standby</span><span className="s-on">Live</span></span>
            </div>
          ))}
        </div>

        {/* drawing title block */}
        <div className="tick-corners absolute bottom-[6vh] right-[6vw] hidden w-[260px] border border-[var(--line)] bg-[var(--surface)] backdrop-blur-sm lg:block">
          {[
            ["Drawing", "OW-002"],
            ["Title", "Sensory capture"],
            ["Subject", "Flange bolt, torque"],
            ["Render", "Illustrative"],
          ].map(([k, v]) => (
            <div key={k} className="mono flex justify-between border-b border-[var(--line)] px-3 py-[7px] last:border-b-0">
              <span className="text-muted">{k}</span>
              <span className="text-ink-2">{v}</span>
            </div>
          ))}
        </div>

        {/* fused timeline */}
        <div
          id="timeline"
          className="absolute bottom-[6vh] left-1/2 hidden w-[min(620px,44vw)] -translate-x-1/2 border border-[var(--line)] bg-[var(--surface)] p-3 backdrop-blur-sm md:block"
          style={{ opacity: 0 }}
          aria-hidden
        >
          <div className="relative">
            {["Sound", "Sight", "Motion", "Touch"].map((name, k) => (
              <div key={name} className="flex items-center gap-3 py-[3px]">
                <span className="mono w-14 text-muted">{name}</span>
                <svg viewBox="0 0 600 26" preserveAspectRatio="none" className="h-[22px] flex-1">
                  <path d={track(k)} fill="none" stroke={k === 1 ? "var(--signal)" : "var(--ink-2)"} strokeWidth="1" vectorEffect="non-scaling-stroke" />
                </svg>
              </div>
            ))}
            <div className="pointer-events-none absolute inset-y-0 left-[68px] right-0">
              <div id="playhead" className="absolute inset-y-[-6px] w-px bg-[var(--signal)]" />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
