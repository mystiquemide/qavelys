export type DocSection =
  | 'Start'
  | 'Tutorials'
  | 'How-to guides'
  | 'Reference'
  | 'Explanations'
  | 'Operations'

export type DocPage = {
  title: string
  slug: string
  section: DocSection
  order: number
  purpose: string
  keywords: string[]
  updated: string
  body: string
}

const rawModules = import.meta.glob<string>('../content/docs/*.md', {
  eager: true,
  import: 'default',
  query: '?raw',
})

function parseFrontmatter(source: string): {
  attributes: Record<string, string>
  body: string
} {
  const match = /^---\n([\s\S]*?)\n---\n([\s\S]*)$/.exec(source)
  if (!match) {
    throw new Error('Documentation page is missing frontmatter')
  }
  const attributes = Object.fromEntries(
    match[1]
      .split('\n')
      .filter(Boolean)
      .map((line) => {
        const separator = line.indexOf(':')
        if (separator === -1) throw new Error(`Invalid frontmatter: ${line}`)
        return [
          line.slice(0, separator).trim(),
          line.slice(separator + 1).trim(),
        ]
      }),
  )
  return { attributes, body: match[2].trim() }
}

export const DOC_SECTIONS: DocSection[] = [
  'Start',
  'Tutorials',
  'How-to guides',
  'Reference',
  'Explanations',
  'Operations',
]

export const DOC_PAGES: DocPage[] = Object.values(rawModules)
  .map((source) => {
    const { attributes, body } = parseFrontmatter(source)
    return {
      title: attributes.title,
      slug: attributes.slug,
      section: attributes.section as DocSection,
      order: Number(attributes.order),
      purpose: attributes.purpose,
      keywords: attributes.keywords.split(',').map((value) => value.trim()),
      updated: attributes.updated,
      body,
    }
  })
  .sort(
    (a, b) =>
      DOC_SECTIONS.indexOf(a.section) - DOC_SECTIONS.indexOf(b.section) ||
      a.order - b.order,
  )

export function getDocPage(pathname: string): DocPage | undefined {
  const slug = pathname === '/docs' ? 'overview' : pathname.replace('/docs/', '')
  return DOC_PAGES.find((page) => page.slug === slug)
}
