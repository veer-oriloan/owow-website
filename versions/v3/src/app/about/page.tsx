import type { Metadata } from "next";
import { Arrow } from "@/components/Chrome";
import { StoryScroller } from "@/components/StoryScroller";
import { LINKS, POSITIONING } from "@/lib/content";

export const metadata: Metadata = {
  title: "Our story",
  description: "Why O’WOW exists: robots learn from what they’re shown, and the real world has to be captured. From demonstration to deployment.",
};

export default function About() {
  return (
    <>
      <section className="wrap pb-6 pt-[128px] md:pt-[150px]" aria-label="Our story">
        <span className="eyebrow rv">Our story</span>
        <h1 className="display rv mt-7 max-w-[13ch] !text-[clamp(2.8rem,6vw,5.8rem)]" style={{ ["--rd" as string]: ".05s" }}>
          Robots can only be as good as what they’re <em>shown.</em>
        </h1>
        <p className="lede rv mt-8" style={{ ["--rd" as string]: ".12s" }}>
          {POSITIONING} Here is why we built it, in five steps — from the problem we kept seeing to the robots it’s for.
        </p>
      </section>

      <section className="wrap" aria-label="Chapters">
        <StoryScroller />
      </section>

      <section className="px-4 py-24 md:px-6" aria-labelledby="about-cta">
        <div className="mx-auto grid max-w-[1400px] gap-4 lg:grid-cols-2">
          <div className="relative overflow-hidden rounded-[28px] bg-[var(--accent)] p-8 text-[#161614] md:p-12">
            <span className="mono opacity-70">For AI &amp; robotics teams</span>
            <h2 id="about-cta" className="h2 mt-5 max-w-[16ch] !text-[clamp(2rem,3.4vw,3.2rem)] !font-[350]">Bring us the model and the tasks it must perform.</h2>
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-dark mt-10">Partner with us <Arrow /></a>
          </div>
          <div className="card p-8 md:p-12">
            <span className="mono muted">For collection partners</span>
            <h2 className="h2 mt-5 max-w-[16ch] !text-[clamp(2rem,3.4vw,3.2rem)]">Put real work on the record, <em>with us.</em></h2>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-ghost mt-10">Become a collection partner <Arrow /></a>
          </div>
        </div>
      </section>
    </>
  );
}
