import type { Answer, Stage } from '../shared/stages'

export interface Interval {
  value: number
  low: number
  high: number
}

export interface Measures {
  model: { name: string; megabytes: number; sure_from: number }
  data: { pods: number; photos: number; devices: number }
  accuracy: Interval
  macro_f1: Interval
  same_devices: { accuracy: number }
  rows: { model: string; test_accuracy: number; macro_f1: number }[]
  stages: { stage: Stage; pods: number; found: number; right: number }[]
  confusion: { stage: Stage; answers: Record<Answer, number> }[]
  calibration: { said: number; right: number }[]
  calibration_error: number
  sure: { share: number; right: number; rest_right: number }
  strangers: { kind: string; photos: number; refused: number; sure_of_a_stage: number }[]
}
