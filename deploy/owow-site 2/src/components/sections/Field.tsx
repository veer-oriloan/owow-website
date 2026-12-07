import { Words } from "../Words";
import { SECTIONS, sectionHeight } from "@/lib/story";

const sec = SECTIONS[2];

const ENVS = [
  { name: "Manufacturing", title: "Assembly lines, machine tending, and the tool work between them.", tasks: ["Assembly", "Machine tending", "Inspection"] },
  { name: "Electronics assembly", title: "Millimetre-scale placement, where a slip is a defect.", tasks: ["Pick & place", "Rework", "Cable routing"] },
  { name: "Logistics", title: "Picking, packing, and palletising at the pace of a shift.", tasks: ["Picking", "Packing", "Palletising"] },
  { name: "Retail", title: "Restocking, facing, and finding things on crowded shelves.", tasks: ["Restocking", "Facing", "Search"] },
  { name: "Hospitality", title: "Turning rooms and carrying trays — care, at speed.", tasks: ["Room turnover", "Tray service", "Linen"] },
  { name: "Agriculture", title: "Uneven ground, living plants, and produce that bruises.", tasks: ["Harvest", "Sorting", "Crating"] },
];

export function Field() {
  return (
    <section id="field" aria-label="Where robots clock in" className="relative" style={{ height: sectionHeight(sec.count) }}>
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <div className="absolute left-5 top-[96px] md:left-[6vw] md:top-[14vh]">
          <p className="eyebrow mb-4">( 03 ) Where robots clock in</p>
          <h2 className="serif text-[36px] leading-[1.0] md:text-[clamp(40px,4vw,58px)]">
            Real places.
            <br />
            <span className="text-ink-2">Real work.</span>
          </h2>
        </div>

        {/* environment index */}
        <ol className="absolute bottom-[8vh] left-[6vw] hidden w-[min(300px,20vw)] md:block">
          {ENVS.map((e, k) => (
            <li key={e.name} data-env={k} data-active={k === 0 ? "true" : "false"} className="relative border-t border-[var(--line)] py-3 last:border-b">
              <span className="bar absolute left-0 top-1/2 h-px w-3 bg-[var(--signal)]" />
              <span className="mono mr-4 opacity-60">{String(k + 1).padStart(2, "0")}</span>
              <span className="text-[clamp(14px,1.2vw,17px)]">{e.name}</span>
            </li>
          ))}
        </ol>

        {ENVS.map((e, k) => (
          <div
            key={e.name}
            data-stop={sec.start + k}
            className="scrim absolute inset-x-5 bottom-[10vh] md:inset-x-auto md:bottom-[8vh] md:right-[6vw] md:w-[min(420px,32vw)]"
          >
            <p className="mono mb-4 text-[var(--signal)]">
              {String(k + 1).padStart(2, "0")} — {e.name}
            </p>
            <p className="serif text-[28px] leading-[1.1] md:text-[34px]">
              <Words text={e.title} />
            </p>
            <div className="mt-6 flex flex-wrap gap-2">
              {e.tasks.map((t) => (
                <span key={t} className="mono rounded-full border border-[var(--line-2)] px-3 py-[6px] text-ink-2">
                  {t}
                </span>
              ))}
            </div>
          </div>
        ))}

        <p className="mono absolute right-[6vw] top-[15vh] hidden text-muted md:block">Illustrative reconstruction — not capture footage</p>
      </div>
    </section>
  );
}
