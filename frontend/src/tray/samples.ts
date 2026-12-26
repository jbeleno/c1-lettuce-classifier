import type { Stage } from '../shared/stages'
import type { Box } from './boxes'
import type { MarkedBox } from './useTray'
import type { Photo } from './trayState'

export interface Sample {
  file: string
  name: string
  width: number
  height: number
  boxes: (Box & { marked: Stage })[]
}

interface Samples {
  credit: { text: string; link: string }
  trays: Sample[]
}

export async function listSamples(): Promise<Samples> {
  const response = await fetch('/samples/samples.json')
  if (!response.ok) throw new Error('The sample trays could not be loaded.')
  return response.json() as Promise<Samples>
}

export async function openSample(sample: Sample, credit: Photo['credit']): Promise<[Photo, MarkedBox[]]> {
  const url = `/samples/${sample.file}`
  const response = await fetch(url)
  if (!response.ok) throw new Error('That sample tray could not be loaded.')
  const { width, height } = sample
  const boxes = sample.boxes.map(({ marked, ...box }) => ({ box, marked }))
  return [{ blob: await response.blob(), url, width, height, credit }, boxes]
}
