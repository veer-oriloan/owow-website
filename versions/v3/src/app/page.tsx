import Link from "next/link";
import { Arrow } from "@/components/Chrome";
import { Drawing } from "@/components/Drawing";
import { HeroSplit } from "@/components/HeroSplit";
import { SensesInspector } from "@/components/SensesInspector";
import { INDUSTRIES, LINKS, MANIFEST, POSITIONING, PROCESS, WHO } from "@/lib/content";

const S = { fill: "none", stroke: "currentColor", strokeWidth: 1.3, vectorEffect: "non-scaling-stroke" as const };
const WHO_ICONS = [
  <svg key="a" viewBox="0 0 48 48" className="h-11 w-11"><circle cx="18" cy="9" r="4" {...S} /><path d="M18 13v14l-5 15M18 27l5 15M18 18l12 4" {...S} /><rect x="30" y="18" width="9" height="9" {...S} stroke="var(--accent)" /><path d="M6 44h36" {...S} opacity=".4" /></svg>,
  <svg key="b" viewBox="0 0 48 48" className="h-11 w-11"><circle cx="24" cy="24" r="15" {...S} /><ellipse cx="24" cy="24" rx="6" ry="15" {...S} /><path d="M9 24h30" {...S} /><ellipse cx="24" cy="24" rx="21" ry="7" {...S} stroke="var(--accent)" strokeDasharray="2 3" transform="rotate(-18 24 24)" /></svg>,
  <svg key="c" viewBox="0 0 48 48" className="h-11 w-11"><path d="M24 10l16 8-16 8-16-8z" {...S} stroke="var(--accent)" /><path d="M8 24l16 8 16-8M8 30l16 8 16-8" {...S} /></svg>,
  <svg key="d" viewBox="0 0 48 48" className="h-11 w-11">{[6, 10, 14, 18, 22, 26, 30, 34, 38, 42].map((x, i) => { const h = [6, 10, 16, 22, 34, 24, 14, 18, 10, 6][i]; return <path key={x} d={`M${x} ${24 - h / 2}v${h}`} {...S} stroke={i === 4 ? "var(--accent)" : "currentColor"} />; })}</svg>,
];

function SecTop({ n, label, right }: { n: string; label: string; right?: string }) {
  return (
    <div className="sec-top">
      <span className="idx"><b>{n}</b>&nbsp;&nbsp;{label}</span>
      {right && <span className="idx">{right}</span>}
    </div>
  );
}

export default function Home() {
  return (
    <>
      {/* ------------------------------------------------------------ hero */}
      <section className="wrap pb-10 pt-[120px] md:pt-[132px]" aria-label="Introduction">
        <span className="eyebrow rv">{POSITIONING}</span>
        <h1 className="display rv mt-7" style={{ ["--rd" as string]: ".05s" }}>
          From demonstration
          <br />
          to <em>deployment.</em>
        </h1>
        <div className="mt-7 grid items-end gap-8 md:grid-cols-[minmax(0,1fr)_auto]">
          <p className="lede rv" style={{ ["--rd" as string]: ".12s" }}>
            Robots learn from what they’re shown. We capture people doing real work — sight, sound, motion and touch, in real workplaces — and turn those demonstrations into verified data your robots can learn from and be deployed with.
          </p>
          <div className="rv flex flex-wrap gap-3" style={{ ["--rd" as string]: ".18s" }}>
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-primary">Partner with us <Arrow /></a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-ghost">Become a collection partner</a>
          </div>
        </div>
        <div className="rv mt-10" style={{ ["--rd" as string]: ".22s" }}>
          <HeroSplit />
        </div>
      </section>

      {/* ------------------------------------------------------------ how */}
      <section id="how" className="wrap sec" aria-labelledby="how-h">
        <SecTop n="01" label="How it works" right="Five stages" />
        <div className="head-2col">
          <h2 id="how-h" className="h2 rv">How a demonstration becomes a <em>deployed</em> robot.</h2>
          <p className="lede rv">People, cameras, pipelines — and the QA to make it worth training on. We start from the model’s failures and carry the work through to evaluation where the robot will actually work.</p>
        </div>
        <ol className="steps">
          {PROCESS.map((p, i) => (
            <li key={p.n} className={`rv ${i === PROCESS.length - 1 ? "last" : ""}`} style={{ ["--rd" as string]: `${i * 0.07}s` }}>
              <span className="mono muted">{p.n}</span>
              <h3 className="mt-5 text-[19px] leading-snug tracking-[-0.015em]">{p.title}</h3>
              <p className="mt-3 text-[14.5px] leading-relaxed text-fg-3">{p.body}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ------------------------------------------------------------ partners */}
      <section id="partners" className="wrap sec !pt-0" aria-labelledby="partners-h">
        <SecTop n="02" label="Partners" right="Two sides of the data" />
        <div className="head-2col">
          <h2 id="partners-h" className="h2 rv">Built for partners on <em>both</em> sides of the data.</h2>
          <p className="lede rv">Teams building robots and models get the data they need, from what we already hold or from collection designed around their gaps. Teams on the ground capture it with us.</p>
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          {/* AI & robotics teams */}
          <article className="card rv flex flex-col">
            <div className="flex flex-col gap-5 p-7 md:p-10">
              <div className="flex items-center justify-between gap-4">
                <span className="mono muted">For AI &amp; robotics teams</span>
                <span className="chip ac">Data partners</span>
              </div>
              <h3 className="h3 max-w-[20ch]">The data your model needs, and a path to deployment.</h3>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-2xl border border-[var(--line)] p-5">
                  <p className="text-[15px] text-fg">Existing datasets</p>
                  <p className="mt-2 text-[14px] leading-relaxed text-fg-3">Multisensory capture we already hold — structured, synced and verified. Tell us the task; we’ll show you what fits.</p>
                </div>
                <div className="rounded-2xl border border-[var(--line)] p-5">
                  <p className="text-[15px] text-fg">Custom collection</p>
                  <p className="mt-2 text-[14px] leading-relaxed text-fg-3">Collection designed around where your model breaks, run in real workplaces through our partner network.</p>
                </div>
              </div>
            </div>
            <div className="mt-auto border-t border-[var(--line)] p-7 md:px-10">
              <div className="mb-2 flex justify-between">
                <span className="mono muted">Example · one capture, as delivered</span>
                <span className="mono muted">Format only</span>
              </div>
              <div className="font-[family-name:var(--mono)]">
                {MANIFEST.map((m) => (
                  <div key={m.file} className="row">
                    <span className="truncate text-fg">{m.file}</span>
                    <span className="truncate text-fg-3">{m.what}</span>
                    <span className={`chip !h-[24px] !text-[11px] ${m.tag === "qa" ? "ac" : ""}`}>{m.tag}</span>
                  </div>
                ))}
              </div>
              <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-primary mt-8">Talk to a founder <Arrow /></a>
            </div>
          </article>

          {/* collection partners */}
          <article className="card rv flex flex-col" style={{ ["--rd" as string]: ".08s" }}>
            <div className="flex flex-col gap-5 p-7 md:p-10">
              <div className="flex items-center justify-between gap-4">
                <span className="mono muted">For collection partners</span>
                <span className="chip">On the ground</span>
              </div>
              <h3 className="h3 max-w-[20ch]">Run capture teams in real workplaces — with us.</h3>
              <p className="max-w-[50ch] text-[15px] leading-relaxed text-fg-2">Our collection runs through partners who can put trained people in real places. We make the work repeatable, measurable and worth training on.</p>
            </div>
            <div className="relative mx-7 aspect-[1050/769] overflow-hidden rounded-2xl border border-[var(--line)] md:mx-10">
              <div className="stage dots absolute inset-0 !rounded-none !border-0" />
              <div className="absolute inset-[6%]">
                <Drawing name="worker_solo" totalMs={2600} strokeWidth={1.6} highlight={["headcam", "imu"]} title="Technical drawing: a technician wearing capture sensors at a workbench" />
              </div>
            </div>
            <div className="mt-auto grid gap-6 p-7 sm:grid-cols-2 md:px-10">
              <div>
                <span className="mono muted">We bring</span>
                <ul className="m-0 mt-3 flex list-none flex-col gap-2 p-0 text-[14.5px] text-fg-2">
                  <li>The brief and the task design</li>
                  <li>Sensor rigs and capture protocol</li>
                  <li>Pipelines and layered QA</li>
                </ul>
              </div>
              <div>
                <span className="mono muted">You bring</span>
                <ul className="m-0 mt-3 flex list-none flex-col gap-2 p-0 text-[14.5px] text-fg-2">
                  <li>People who do the work</li>
                  <li>Access to real workplaces</li>
                  <li>Teams that can run on the ground</li>
                </ul>
              </div>
              <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-ghost w-fit">Become a collection partner <Arrow /></a>
            </div>
          </article>
        </div>
      </section>

      {/* ------------------------------------------------------------ senses */}
      <section id="senses" className="wrap sec !pt-0" aria-labelledby="senses-h">
        <SecTop n="03" label="The full sensory range" right="Captured together" />
        <div className="head-2col">
          <h2 id="senses-h" className="h2 rv">Four senses. One <em>fused</em> signal.</h2>
          <p className="lede rv">A person turning a bolt hears it seat, sees the tool, feels the torque in the wrist and the grip in the fingers. We capture all of it, together — so a model learns the whole act, not a slice of it.</p>
        </div>
        <div className="rv"><SensesInspector /></div>
      </section>

      {/* ------------------------------------------------------------ industries */}
      <section id="industries" className="wrap sec !pt-0" aria-labelledby="ind-h">
        <SecTop n="04" label="Where robots clock in" right="Six industries" />
        <div className="head-2col">
          <h2 id="ind-h" className="h2 rv">Real places. <em>Real</em> work.</h2>
          <p className="lede rv">We capture where the work actually happens — and where your robots will be deployed. Each setting has its own tasks, tools and ways of going wrong.</p>
        </div>
        <div className="grid gap-x-4 gap-y-12 sm:grid-cols-2 lg:grid-cols-3">
          {INDUSTRIES.map((e, i) => (
            <article key={e.key} className="group rv flex flex-col gap-5" style={{ ["--rd" as string]: `${(i % 3) * 0.08}s` }}>
              <div className="stage dots relative aspect-[16/11] transition-[border-color,transform] duration-500 group-hover:-translate-y-1 group-hover:border-[var(--line-2)]">
                <div className="stage-meta left-5 top-4"><span className="text-[var(--accent)]">{e.plate}</span>{e.name}</div>
                <div className="absolute inset-[14%_7%_7%_7%]">
                  <Drawing name={e.key} totalMs={2600} strokeWidth={1.2} title={`Technical drawing: ${e.name.toLowerCase()} scene`} />
                </div>
              </div>
              <div className="flex flex-col gap-3 px-1">
                <h3 className="text-[19px] leading-snug tracking-[-0.01em]">{e.title}</h3>
                <div className="flex flex-wrap gap-2">
                  {e.tasks.map((t) => <span key={t} className="chip">{t}</span>)}
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* ------------------------------------------------------------ who */}
      <section className="wrap sec !pt-0" aria-labelledby="who-h">
        <SecTop n="05" label="Who trains on it" />
        <div className="head-2col">
          <h2 id="who-h" className="h2 rv">For the teams teaching machines to <em>work</em> in the world.</h2>
        </div>
        <div className="grid border-t border-[var(--line)] sm:grid-cols-2 lg:grid-cols-4">
          {WHO.map((w, i) => (
            <div key={w.name} className={`rv flex min-h-[220px] flex-col justify-between gap-10 border-b border-[var(--line)] py-8 sm:px-6 ${i ? "lg:border-l" : "lg:pl-0"} ${i % 2 ? "sm:border-l" : ""}`} style={{ ["--rd" as string]: `${i * 0.07}s` }}>
              <div className="text-fg-2">{WHO_ICONS[i]}</div>
              <div>
                <p className="h3 !text-[24px]">{w.name}</p>
                <p className="mt-1 text-[14.5px] text-fg-3">{w.sub}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ------------------------------------------------------------ story teaser */}
      <section className="wrap sec !pt-0" aria-labelledby="story-h">
        <SecTop n="06" label="Why we exist" />
        <div className="grid items-center gap-12 lg:grid-cols-[1fr_1.25fr]">
          <div className="flex flex-col items-start gap-6">
            <h2 id="story-h" className="h2 rv">The real world isn’t on the <em>internet.</em></h2>
            <p className="lede rv">Text was already there, waiting to be scraped. How people actually turn a bolt, stock a shelf or pick fruit — with every sense recorded — has to be captured. That’s why we started.</p>
            <Link href="/about" className="btn btn-ghost rv">Read our story <Arrow /></Link>
          </div>
          <div className="relative aspect-[1050/465] w-full">
            <Drawing name="terrain" totalMs={3000} strokeWidth={1.5} title="Contour drawing of rolling terrain on a survey grid" />
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------ CTA (orange band) */}
      <section className="px-4 pb-24 md:px-6" aria-labelledby="cta-h">
        <div className="relative mx-auto max-w-[1400px] overflow-hidden rounded-[28px] bg-[var(--accent)] px-7 py-20 text-[#161614] md:px-16 md:py-28">
          <span className="mono opacity-70">For AI &amp; robotics teams</span>
          <h2 id="cta-h" className="h2 mt-6 max-w-[18ch] !font-[350]">Bring us the model, the tasks it must perform, and the limitations holding it back.</h2>
          <div className="mt-12 flex flex-wrap gap-3">
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-dark">Partner with us <Arrow /></a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn border-[#161614]/30 text-[#161614] hover:bg-[#161614]/10">Become a collection partner</a>
          </div>
          <svg className="pointer-events-none absolute -right-24 -top-24 hidden h-[520px] w-[520px] opacity-25 md:block" viewBox="0 0 200 200" fill="none" aria-hidden>
            {[30, 50, 70, 90].map((r) => <circle key={r} cx="100" cy="100" r={r} stroke="#161614" strokeWidth=".6" />)}
            <path d="M100 0v200M0 100h200" stroke="#161614" strokeWidth=".6" />
          </svg>
        </div>
      </section>
    </>
  );
}
