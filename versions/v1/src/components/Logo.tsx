/**
 * PLACEHOLDER LOGO — swap for the official O'WOW mark before launch.
 * A lens-like ring with an off-centre "capture" dot + a simple wordmark.
 */
export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`} aria-label="OWOW">
      <svg width="22" height="22" viewBox="0 0 22 22" fill="none" aria-hidden>
        <circle cx="11" cy="11" r="9.5" stroke="currentColor" strokeWidth="1.5" />
        <circle cx="11" cy="11" r="5" stroke="currentColor" strokeWidth="1.5" opacity="0.5" />
        <circle cx="14.2" cy="7.8" r="2.2" fill="var(--signal)" />
      </svg>
      <span className="text-[17px] font-semibold tracking-[-0.03em]">owow</span>
    </span>
  );
}
