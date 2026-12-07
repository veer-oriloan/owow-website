import { Words } from "../Words";
import { LINKS, SECTIONS, sectionHeight } from "@/lib/story";

const sec = SECTIONS[0];

/** Right-hand story beat (DataCurve-style sentence + supporting line). */
function Beat({ stop, title, body }: { stop: number; title: string; body?: string }) {
  return (
    <div
      data-stop={stop}
      className="scrim absolute inset-x-5 bottom-[12vh] md:inset-x-auto md:bottom-auto md:right-[7vw] md:top-1/2 md:w-[min(500px,38vw)] md:-translate-y-1/2"
    >
      <p className="serif text-[32px] leading-[1.08] text-ink md:text-[46px]">
        <Words text={title} />
      </p>
      {body && <p className="mt-6 max-w-[420px] text-[15px] leading-relaxed text-ink-2 md:text-[16px]">{body}</p>}
    </div>
  );
}

export function Story() {
  return (
    <section id="story" aria-label="What O’WOW does" className="relative" style={{ height: sectionHeight(sec.count) }}>
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        {/* 01 — hero */}
        <div data-stop={0} data-first="true" className="absolute inset-x-5 bottom-[8vh] md:left-[6vw] md:right-auto md:bottom-[11vh] md:max-w-[720px]">
          <p className="eyebrow mb-6 flex items-center gap-3">
            <span className="inline-block h-px w-8 bg-[var(--signal)]" />
            Data intelligence for Physical AI
          </p>
          <h1 className="serif text-[54px] leading-[0.98] text-ink sm:text-[76px] md:text-[clamp(64px,7.2vw,104px)]">
            We teach robots
            <br />
            to tie <em className="italic text-[var(--signal)]">the knot.</em>
          </h1>
          <p className="mt-8 max-w-[470px] text-[16px] leading-relaxed text-ink-2 md:text-[17px]">
            Robots learn from what they&rsquo;re shown. We know what&rsquo;s worth showing, then capture, structure, and verify it at global scale.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-signal">
              Talk to a founder <span aria-hidden>→</span>
            </a>
            <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-ghost">
              Join as a partner
            </a>
          </div>
        </div>
        <div data-stop={0} data-first="true" className="absolute right-[6vw] top-1/2 hidden -translate-y-1/2 md:block">
          <div className="mono flex flex-col items-end gap-2 text-muted">
            <span>Scroll</span>
            <span className="block h-16 w-px bg-gradient-to-b from-[var(--ink-2)] to-transparent" />
          </div>
        </div>

        <Beat
          stop={1}
          title="Robots learn from what they’re shown."
          body="Physical AI models don’t fail for lack of data hours. They fail because the data they trained on never confronted the states that matter."
        />
        <div data-stop={2} className="scrim absolute inset-x-5 top-[18vh] md:left-auto md:right-[7vw] md:w-[min(560px,42vw)]">
          <p className="serif text-[32px] leading-[1.08] md:text-[46px]">
            <Words text="Text was already on the internet, waiting to be scraped. The real world isn’t." />
          </p>
        </div>
        <Beat
          stop={3}
          title="Every usable hour has to be captured by someone, somewhere, doing something real."
          body="There’s no shortcut for that. So we don’t scrape. We go and get it."
        />
        <Beat
          stop={4}
          title="People, cameras, pipelines — and the QA to make it worth training on."
          body="We start from the model’s failures, then connect targeted collection, layered quality checks and continuous evaluation to the tasks it must perform."
        />
      </div>
    </section>
  );
}
