import type { Metadata } from "next";
import { Arrow } from "@/components/Chrome";
import { StoryFilm } from "@/components/StoryFilm";
import { LINKS, POSITIONING } from "@/lib/content";

export const metadata: Metadata = {
  title: "Our story",
  description: "Why O’WOW exists: robots learn from what they’re shown, and the real world has to be captured. From demonstration to deployment.",
};

export default function About() {
  return (
    <>
      <section className="wrap flex min-h-[86svh] flex-col justify-end pb-20 pt-[140px]" aria-label="Our story">
        <p className="hud flex items-center gap-3"><span className="inline-block h-px w-8 bg-[var(--accent)]" />Our story</p>
        <h1 className="xl rv mt-8 max-w-[12ch]">Robots can only be as good as what they’re <span className="ac">shown.</span></h1>
        <p className="lede rv mt-8">{POSITIONING} Here is why we built it — five chapters, from the problem we kept seeing to the robots it’s for.</p>
      </section>

      <StoryFilm />

      <section className="grid gap-px bg-[var(--line)] lg:grid-cols-2" aria-labelledby="about-cta">
        <div className="bg-[var(--accent)] p-[var(--pad)] py-24 text-[#0f0f0e]">
          <p className="hud !text-[#0f0f0e] opacity-70">For AI &amp; robotics teams</p>
          <h2 id="about-cta" className="lg mt-6 max-w-[12ch]">Bring us the model and the tasks it must perform.</h2>
          <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-dark mt-10">Partner with us <Arrow /></a>
        </div>
        <div className="bg-[var(--bg)] p-[var(--pad)] py-24">
          <p className="hud">For collection partners</p>
          <h2 className="lg mt-6 max-w-[12ch]">Put real work on the record, <span className="ac">with us.</span></h2>
          <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-line mt-10">Become a collection partner <Arrow /></a>
        </div>
      </section>
    </>
  );
}
