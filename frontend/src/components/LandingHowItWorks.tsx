const STEPS = [
  {
    step: '01',
    title: 'Request a media key',
    body: 'Your app asks for a path such as product/hero.png or demo/session-id.png.',
  },
  {
    step: '02',
    title: 'B2 miss',
    body: 'If the object is not in Backblaze B2, the origin resolves a generation rule for that key.',
  },
  {
    step: '03',
    title: 'Generate and validate',
    body: 'Candidates are produced, checked for format and dimensions, and one winner is promoted.',
  },
  {
    step: '04',
    title: 'Store, then HIT',
    body: 'Final asset, rejects, manifest, and receipt land in B2. Later requests serve from storage.',
  },
] as const

/**
 * L3 How it works — SR-71 section only.
 *
 * Layout: open canvas rows (not cards), 12-col step/title/body.
 * Hairline section dividers only.
 * Do not touch L1 nav or L2 hero.
 */
export function LandingHowItWorks() {
  return (
    <section
      className="border-t border-border py-16 lg:py-24"
      aria-labelledby="how-heading"
    >
      <div className="mb-10 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between sm:gap-8">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-fg-muted">
            How it works
          </p>
          <h2
            id="how-heading"
            className="mt-2 text-3xl font-medium tracking-tight text-fg sm:text-4xl"
          >
            Request. Miss. Generate. Hit.
          </h2>
        </div>
        <p className="max-w-sm text-sm leading-relaxed text-fg-muted">
          Four real steps. The API returns when the work is finished. No fake
          progress bars.
        </p>
      </div>

      <ol className="border-t border-border">
        {STEPS.map((item) => (
          <li
            key={item.step}
            className="grid grid-cols-1 gap-2 border-b border-border py-6 sm:grid-cols-12 sm:gap-6 sm:py-8"
          >
            <span className="font-mono text-sm text-brand sm:col-span-1">
              {item.step}
            </span>
            <h3 className="text-lg font-medium tracking-tight text-fg sm:col-span-4">
              {item.title}
            </h3>
            <p className="text-fg-muted sm:col-span-7">{item.body}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
