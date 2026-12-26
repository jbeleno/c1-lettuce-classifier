export const STAGES = [
  { key: 'empty_pod', name: 'Empty', looksLike: 'A closed lid or an empty basket: nothing is planted.' },
  { key: 'pod', name: 'Sown', looksLike: 'A plug of substrate with nothing showing yet.' },
  { key: 'germination', name: 'Sprouting', looksLike: 'The first small leaves are out of the plug.' },
  { key: 'young', name: 'Young', looksLike: 'Open leaves, with the tray still visible around them.' },
  { key: 'Ready', name: 'Ready', looksLike: 'A full head that hides its pod.' },
] as const

export type Stage = (typeof STAGES)[number]['key']
export type Answer = Stage | 'something_else'

export const ANSWERS: Answer[] = [...STAGES.map((stage) => stage.key), 'something_else']

export function describe(answer: Answer): { name: string; looksLike: string; mark: string } {
  const position = STAGES.findIndex((stage) => stage.key === answer)
  if (position < 0) {
    return { name: 'Not a lettuce pod', looksLike: 'It looks like no pod of these trays.', mark: '?' }
  }
  return { ...STAGES[position], mark: String(position + 1) }
}

export const percent = (share: number): string => `${Math.round(share * 100)}\u00a0%`
