import { Arrow } from "@/components/Chrome";
import { HeroFilm } from "@/components/HeroFilm";
import { IndustryReel } from "@/components/IndustryReel";
import { LayerStack } from "@/components/LayerStack";
import { PovHud } from "@/components/PovHud";
import { SensesFilm } from "@/components/SensesFilm";
import { Statement } from "@/components/Statement";
import { LINKS, WHO } from "@/lib/content";

export default function Home() {
  return (
    <>
      <HeroFilm />

      <Statement
        kicker="Why we exist"
        text="Robots learn from what they’re *shown.* The real world isn’t on the internet — every usable hour has to be *captured* by someone, somewhere, doing something real."
      />

      <PovHud />

      <LayerStack />

      {/* ------------------------------------------------------------ senses */}
      <section id="senses" className="wrap py-[clamp(100px,12vw,180px)]" aria-labelledby="senses-h">
        <p className="kick mb-8"><b>03</b>The full sensory range</p>
        <div className="mb-14 grid items-end gap-8 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] lg:gap-16">
          <h2 id="senses-h" className="lg rv max-w-[12ch]">Four senses. One <span className="ac">fused</span> signal.</h2>
          <p className="lede rv">A person turning a bolt hears it seat, sees the tool, feels the torque in the wrist and the grip in the fingers. We capture all of it, together — so a model learns the whole act.</p>
        </div>
        <SensesFilm />
      </section>

      <IndustryReel />

      {/* ------------------------------------------------------------ partners */}
      <section id="partners" className="py-[clamp(100px,12vw,180px)]" aria-labelledby="partners-h">
        <div className="wrap">
          <p className="kick mb-8"><b>05</b>Partners</p>
          <h2 id="partners-h" className="lg rv max-w-[14ch]">Two sides of the same <span className="ac">data.</span></h2>
        </div>
        <div className="mt-14 grid gap-px bg-[var(--line)] lg:grid-cols-2">
          {[
            {
              img: "/renders/hero/robot_40.webp", who: "For AI & robotics teams", title: "The data your robots need — and a path to deployment.",
              points: ["Existing datasets, already structured and verified", "Custom collection designed around your model’s failures", "Evaluation against the tasks it must perform"],
              cta: { href: LINKS.founder, label: "Partner with us", primary: true },
            },
            {
              img: "/renders/hero/human_10.webp", who: "For collection partners", title: "Run capture teams in real workplaces — with us.",
              points: ["We bring the brief, the sensor rigs and the QA", "You bring the people and the places", "Real work, made repeatable and worth training on"],
              cta: { href: LINKS.partner, label: "Become a collection partner", primary: false },
            },
          ].map((c, i) => (
            <article key={c.who} className="group relative flex min-h-[640px] flex-col justify-end overflow-hidden bg-[var(--bg)] p-[var(--pad)]">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={c.img} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover opacity-80 transition-transform duration-[1.4s] ease-[var(--ease)] group-hover:scale-[1.04]" style={{ objectPosition: i ? "62% 50%" : "70% 50%" }} />
              <div className="absolute inset-0 bg-[linear-gradient(0deg,rgba(15,15,14,.96)_8%,rgba(15,15,14,.55)_48%,rgba(15,15,14,.1)_100%)]" />
              <div className="relative flex flex-col items-start gap-6">
                <span className="hud"><span className="ac">●</span> {c.who}</span>
                <h3 className="md max-w-[20ch] !text-[clamp(1.6rem,2.6vw,2.4rem)]">{c.title}</h3>
                <ul className="m-0 flex list-none flex-col gap-2 p-0 text-[15px] text-fg-2">
                  {c.points.map((pt) => <li key={pt} className="flex gap-3"><span className="ac">—</span>{pt}</li>)}
                </ul>
                <a href={c.cta.href} target="_blank" rel="noreferrer" className={`btn ${c.cta.primary ? "btn-primary" : "btn-line"} mt-2`}>{c.cta.label} <Arrow /></a>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* ------------------------------------------------------------ who trains on it */}
      <section className="wrap pb-[clamp(100px,12vw,180px)]" aria-labelledby="who-h">
        <p className="kick mb-8"><b>06</b>Who trains on it</p>
        <div className="grid gap-x-10 gap-y-14 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
          <h2 id="who-h" className="lg rv max-w-[11ch]">For teams teaching machines to work.</h2>
          <div className="grid border-t border-[var(--line)] sm:grid-cols-2">
            {WHO.map((w, i) => (
              <div key={w.name} className={`rv flex items-baseline justify-between gap-6 border-b border-[var(--line)] py-6 ${i % 2 === 0 ? "sm:pr-8" : "sm:border-l sm:pl-8"}`} style={{ ["--rd" as string]: `${i * 0.06}s` }}>
                <span className="md !text-[22px]">{w.name}</span>
                <span className="hud dim text-right">{w.sub}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------ CTA */}
      <section className="relative overflow-hidden bg-[var(--accent)] text-[#0f0f0e]" aria-labelledby="cta-h">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/renders/hero/robot_47.webp" alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover opacity-90 mix-blend-multiply grayscale" style={{ objectPosition: "75% 50%" }} />
        <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(255,90,31,1)_30%,rgba(255,90,31,.2)_75%)]" />
        <div className="wrap relative py-[clamp(110px,14vw,200px)]">
          <p className="hud !text-[#0f0f0e] opacity-70">For AI &amp; robotics teams</p>
          <h2 id="cta-h" className="xl mt-8 max-w-[13ch] !text-[clamp(2.6rem,6vw,6.4rem)]">Bring us the model and the tasks it must perform.</h2>
          <p className="mt-8 max-w-[46ch] text-[17px] leading-relaxed text-[#0f0f0e]/75">And the limitations holding it back. We’ll show you what it takes to get from demonstration to deployment.</p>
          <div className="mt-10 flex flex-wrap gap-3">
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-dark">Partner with us <Arrow /></a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn border-[#0f0f0e]/40 text-[#0f0f0e] hover:text-[var(--fg)] before:bg-[#0f0f0e]">Become a collection partner</a>
          </div>
        </div>
      </section>
    </>
  );
}
