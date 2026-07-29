import { Menu, Search, X } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { HealthState } from '../api/types'
import { AppShell } from '../components/AppShell'
import { MermaidDiagram } from '../components/MermaidDiagram'
import { DOC_PAGES, DOC_SECTIONS, getDocPage } from '../docs/content'
import { Link } from '../lib/router'
import { usePathname } from '../lib/router-state'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

export function Docs({ health, onRetryHealth }: Props) {
  const pathname = usePathname().split('?')[0]
  const current = getDocPage(pathname)
  const [query, setQuery] = useState('')
  const [navigationOpen, setNavigationOpen] = useState(false)

  useEffect(() => {
    setNavigationOpen(false)
  }, [pathname])

  const matches = useMemo(() => {
    const needle = query.trim().toLowerCase()
    if (!needle) return DOC_PAGES
    return DOC_PAGES.filter((page) =>
      [page.title, page.purpose, page.section, page.body, ...page.keywords]
        .join(' ')
        .toLowerCase()
        .includes(needle),
    )
  }, [query])

  const currentIndex = current ? DOC_PAGES.indexOf(current) : -1
  const previous = currentIndex > 0 ? DOC_PAGES[currentIndex - 1] : undefined
  const next =
    currentIndex >= 0 && currentIndex < DOC_PAGES.length - 1
      ? DOC_PAGES[currentIndex + 1]
      : undefined

  return (
    <AppShell
      health={health}
      onRetryHealth={onRetryHealth}
    >
      <div className="border-b border-border pb-5 lg:hidden">
        <button
          type="button"
          onClick={() => setNavigationOpen((open) => !open)}
          className="inline-flex min-h-11 items-center gap-2 text-sm font-medium"
          aria-expanded={navigationOpen}
          aria-controls="docs-navigation"
        >
          {navigationOpen ? <X size={18} /> : <Menu size={18} />}
          {navigationOpen ? 'Close documentation menu' : 'Browse documentation'}
        </button>
      </div>

      <div className="grid min-h-[calc(100vh-10rem)] grid-cols-1 lg:grid-cols-[250px_minmax(0,1fr)] lg:gap-12">
        <aside
          id="docs-navigation"
          className={[
            'border-border py-6 lg:block lg:border-r lg:pr-8',
            navigationOpen ? 'block border-b' : 'hidden',
          ].join(' ')}
        >
          <label className="relative block">
            <span className="sr-only">Search documentation</span>
            <Search
              size={16}
              className="pointer-events-none absolute left-3 top-3 text-fg-muted"
              aria-hidden
            />
            <input
              name="documentation-search"
              aria-label="Search documentation"
              autoComplete="off"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search docs"
              className="h-10 w-full border border-border bg-bg-muted pl-9 pr-3 text-sm outline-none focus:border-brand"
            />
          </label>

          <nav className="mt-7 space-y-7" aria-label="Documentation">
            {DOC_SECTIONS.map((section) => {
              const pages = matches.filter((page) => page.section === section)
              if (!pages.length) return null
              return (
                <div key={section}>
                  <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-fg-muted">
                    {section}
                  </p>
                  <div className="flex flex-col">
                    {pages.map((page) => {
                      const href =
                        page.slug === 'overview'
                          ? '/docs'
                          : `/docs/${page.slug}`
                      const active = current?.slug === page.slug
                      return (
                        <Link
                          key={page.slug}
                          to={href}
                          aria-current={active ? 'page' : undefined}
                          className={[
                            'flex min-h-11 items-center border-l py-1.5 pl-3 text-sm transition-colors',
                            active
                              ? 'border-brand font-medium text-fg'
                              : 'border-border text-fg-muted hover:border-fg-muted hover:text-fg',
                          ].join(' ')}
                        >
                          {page.title}
                        </Link>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </nav>
          {matches.length === 0 && (
            <p className="mt-6 text-sm text-fg-muted">
              No pages match that search. Try a route, service, or error code.
            </p>
          )}
        </aside>

        <article className="min-w-0 py-8 lg:max-w-[880px] lg:py-12">
          {current ? (
            <>
              <div className="border-b border-border pb-7">
                <p className="text-xs font-semibold uppercase tracking-wider text-brand">
                  {current.section}
                </p>
                <h1 className="mt-3 text-4xl font-semibold leading-tight sm:text-5xl">
                  {current.title}
                </h1>
                <p className="mt-4 max-w-3xl text-lg text-fg-muted">
                  {current.purpose}
                </p>
              </div>

              <div className="docs-prose">
                <Markdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    a: ({ href = '', children, ...props }) =>
                      href.startsWith('/docs') ? (
                        <Link to={href} {...props}>
                          {children}
                        </Link>
                      ) : (
                        <a href={href} {...props}>
                          {children}
                        </a>
                      ),
                    code: ({ className, children, ...props }) => {
                      const language = /language-(\w+)/.exec(className ?? '')?.[1]
                      if (language === 'mermaid') {
                        return (
                          <MermaidDiagram
                            source={String(children).replace(/\n$/, '')}
                          />
                        )
                      }
                      return (
                        <code className={className} {...props}>
                          {children}
                        </code>
                      )
                    },
                  }}
                >
                  {current.body}
                </Markdown>
              </div>

              <div className="mt-12 border-t border-border pt-6">
                <p className="text-xs text-fg-muted">
                  Last updated: {current.updated}
                </p>
                <div className="mt-6 grid gap-4 sm:grid-cols-2">
                  {previous ? (
                    <Link
                      to={
                        previous.slug === 'overview'
                          ? '/docs'
                          : `/docs/${previous.slug}`
                      }
                      className="border border-border p-4 transition-colors hover:border-fg-muted"
                    >
                      <span className="block text-xs text-fg-muted">
                        Previous
                      </span>
                      <span className="mt-1 block font-medium">
                        {previous.title}
                      </span>
                    </Link>
                  ) : (
                    <span />
                  )}
                  {next && (
                    <Link
                      to={`/docs/${next.slug}`}
                      className="border border-border p-4 text-right transition-colors hover:border-fg-muted"
                    >
                      <span className="block text-xs text-fg-muted">Next</span>
                      <span className="mt-1 block font-medium">
                        {next.title}
                      </span>
                    </Link>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-danger">
                Documentation
              </p>
              <h1 className="mt-3 text-4xl font-semibold">Page not found</h1>
              <p className="mt-4 text-fg-muted">
                This documentation route does not exist.
              </p>
              <Link
                to="/docs"
                className="mt-6 inline-flex bg-brand px-4 py-2.5 font-semibold text-white"
              >
                Open documentation home
              </Link>
            </div>
          )}
        </article>
      </div>
    </AppShell>
  )
}
