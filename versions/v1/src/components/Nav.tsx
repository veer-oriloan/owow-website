import Link from "next/link";
import { Logo } from "./Logo";
import { LINKS } from "@/lib/story";

export function Nav() {
  return (
    <header className="pointer-events-none fixed inset-x-0 top-4 z-40 flex justify-center px-4">
      <nav
        aria-label="Primary"
        className="pointer-events-auto flex h-14 w-full max-w-[560px] items-center gap-3 rounded-full border border-[var(--line)] bg-[rgba(17,18,21,0.72)] pl-5 pr-2 backdrop-blur-xl"
      >
        <Link href="/" className="text-ink">
          <Logo />
        </Link>
        <span className="h-5 w-px bg-[var(--line-2)]" aria-hidden />
        <div className="hidden items-center gap-5 text-[14px] text-ink-2 sm:flex">
          <a href="#story" className="hover:text-ink">Story</a>
          <a href="#senses" className="hover:text-ink">Senses</a>
          <a href="#field" className="hover:text-ink">Field</a>
        </div>
        <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-signal ml-auto !h-10 !px-4 !text-[13px]">
          Talk to a founder
        </a>
      </nav>
    </header>
  );
}
