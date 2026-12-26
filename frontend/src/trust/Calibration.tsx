import { percent } from '../shared/stages'
import type { Measures } from './measures'

interface Props {
  bins: Measures['calibration']
  sure: Measures['sure']
  from: number
}

const SIDE = 240
const place = (share: number) => share * SIDE

/** When it says 80 %, is it right 8 times out of 10? On the diagonal, yes. */
export function Calibration({ bins, sure, from }: Props) {
  return (
    <section className="calibration">
      <div>
        <h2>When it says it is sure</h2>
        <p>
          From {percent(from)} up it says it is sure. That happens on {percent(sure.share)} of the pods, and there it is
          right {percent(sure.right)} of the time. On the rest, drawn with a dashed ring, only{' '}
          {percent(sure.rest_right)}.
        </p>
        <p className="note">On the diagonal, a pod read with 80 % is right 8 times out of 10.</p>
      </div>
      <svg viewBox={`-36 -8 ${SIDE + 48} ${SIDE + 44}`} role="img" aria-label="Confidence against how often it is right">
        {[0, 0.5, 1].map((share) => (
          <g key={share}>
            <line x1={0} x2={SIDE} y1={SIDE - place(share)} y2={SIDE - place(share)} className="grid" />
            <text x={-6} y={SIDE - place(share) + 4} textAnchor="end">
              {Math.round(share * 100)}
            </text>
            <text x={place(share)} y={SIDE + 16} textAnchor="middle">
              {Math.round(share * 100)}
            </text>
          </g>
        ))}
        <line x1={0} y1={SIDE} x2={SIDE} y2={0} className="diagonal" />
        {bins.map(({ said, right }) => (
          <circle key={said} cx={place(said)} cy={SIDE - place(right)} r={5}>
            <title>{`It said ${percent(said)}, it was right ${percent(right)}`}</title>
          </circle>
        ))}
        <text x={SIDE / 2} y={SIDE + 32} textAnchor="middle">
          What it said (%)
        </text>
      </svg>
    </section>
  )
}
