/** The centre and the size of a pod, as fractions of the photo. */
export interface Box {
  x: number
  y: number
  width: number
  height: number
}

export const SMALLEST = 0.04
const LARGEST = 0.9

const within = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value))

export function keepInside(box: Box): Box {
  const width = within(box.width, SMALLEST, LARGEST)
  const height = within(box.height, SMALLEST, LARGEST)
  return {
    width,
    height,
    x: within(box.x, width / 2, 1 - width / 2),
    y: within(box.y, height / 2, 1 - height / 2),
  }
}

/** A box that looks square on screen, whatever the shape of the photo. */
export function squareAt(x: number, y: number, side: number, photo: { width: number; height: number }): Box {
  const shortest = Math.min(photo.width, photo.height)
  return keepInside({ x, y, width: (side * shortest) / photo.width, height: (side * shortest) / photo.height })
}

export const grow = (box: Box, times: number): Box =>
  keepInside({ ...box, width: box.width * times, height: box.height * times })

const STEP = 0.01

/** Arrows move the box and + and - change its size. Any other key gives null. */
export function withKey(box: Box, key: string): Box | null {
  const moves: Record<string, () => Box> = {
    ArrowLeft: () => ({ ...box, x: box.x - STEP }),
    ArrowRight: () => ({ ...box, x: box.x + STEP }),
    ArrowUp: () => ({ ...box, y: box.y - STEP }),
    ArrowDown: () => ({ ...box, y: box.y + STEP }),
    '+': () => grow(box, 1.1),
    '=': () => grow(box, 1.1),
    '-': () => grow(box, 1 / 1.1),
  }
  return key in moves ? keepInside(moves[key]()) : null
}
