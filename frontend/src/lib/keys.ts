export type StudioMode = 'product' | 'lifestyle' | 'social'

export const MODE_OPTIONS: Array<{
  id: StudioMode
  label: string
  prefix: 'product/' | 'demo/' | 'social/'
}> = [
  { id: 'product', label: 'Product', prefix: 'product/' },
  { id: 'lifestyle', label: 'Lifestyle', prefix: 'demo/' },
  { id: 'social', label: 'Social', prefix: 'social/' },
]

export function mintAssetKey(mode: StudioMode): string {
  const option = MODE_OPTIONS.find((m) => m.id === mode) ?? MODE_OPTIONS[1]
  const stamp = new Date()
    .toISOString()
    .replace(/[-:]/g, '')
    .replace(/\.\d{3}Z$/, '')
    .replace('T', '-')
  const rand = Math.random().toString(36).slice(2, 8)
  return `${option.prefix}session-${stamp}-${rand}.png`
}
