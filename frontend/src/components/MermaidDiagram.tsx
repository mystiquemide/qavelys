import { useEffect, useId, useState } from 'react'

type Props = {
  source: string
}

export function MermaidDiagram({ source }: Props) {
  const reactId = useId()
  const [svg, setSvg] = useState('')
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    const render = async () => {
      try {
        const mermaid = (await import('mermaid')).default
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: 'strict',
          theme: 'base',
          themeVariables: {
            primaryColor: '#f7f4ef',
            primaryTextColor: '#141314',
            primaryBorderColor: '#fb460d',
            lineColor: '#696869',
            fontFamily: 'DM Sans, sans-serif',
          },
        })
        const id = `qavelys-diagram-${reactId.replace(/:/g, '')}`
        const result = await mermaid.render(id, source)
        if (active) setSvg(result.svg)
      } catch {
        if (active) setFailed(true)
      }
    }
    void render()
    return () => {
      active = false
    }
  }, [reactId, source])

  if (failed) {
    return (
      <pre className="docs-code" aria-label="Diagram source">
        <code>{source}</code>
      </pre>
    )
  }
  if (!svg) {
    return (
      <div className="docs-diagram-loading" role="status">
        Rendering diagram
      </div>
    )
  }
  return (
    <div
      className="docs-diagram"
      role="img"
      aria-label="Documentation diagram"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}
