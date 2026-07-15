import Link from "next/link";

export function Nav() {
  return (
    <header
      className="sticky top-0 z-10 border-b backdrop-blur"
      style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-1)" }}
    >
      <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
        <Link href="/" className="text-sm font-semibold tracking-wide">
          GRIDPILOT AI
        </Link>
        <nav className="flex gap-4 text-sm" style={{ color: "var(--text-secondary)" }}>
          <Link href="/" className="hover:text-[var(--text-primary)]">
            Fleet Overview
          </Link>
          <Link href="/incidents" className="hover:text-[var(--text-primary)]">
            AI Operations Center
          </Link>
        </nav>
      </div>
    </header>
  );
}
