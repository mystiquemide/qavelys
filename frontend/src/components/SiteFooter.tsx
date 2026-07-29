import { Link } from '../lib/router'

export function SiteFooter() {
  return (
    <footer className="border-t border-border" aria-label="Site footer">
      <div className="mx-auto flex w-full max-w-[1600px] flex-col gap-4 px-4 py-6 text-xs text-fg-muted sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-10">
        <p>© 2026 Qavelys. Generate once. Serve from B2.</p>
        <nav className="flex flex-wrap items-center gap-x-5" aria-label="Footer">
          <Link
            to="/docs"
            className="inline-flex min-h-11 items-center transition-colors hover:text-fg"
          >
            Documentation
          </Link>
          <Link
            to="/docs/security"
            className="inline-flex min-h-11 items-center transition-colors hover:text-fg"
          >
            Security
          </Link>
          <a
            href="/api/docs"
            className="inline-flex min-h-11 items-center transition-colors hover:text-fg"
          >
            API explorer
          </a>
          <a
            href="https://github.com/mystiquemide/qavelys"
            className="inline-flex min-h-11 items-center transition-colors hover:text-fg"
            target="_blank"
            rel="noreferrer"
          >
            GitHub
          </a>
        </nav>
      </div>
    </footer>
  )
}
