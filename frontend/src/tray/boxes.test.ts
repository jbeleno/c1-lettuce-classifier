import { expect, test } from 'vitest'
import { grow, keepInside, squareAt, withKey } from './boxes'

const middle = { x: 0.5, y: 0.5, width: 0.2, height: 0.2 }

test('a box never leaves the photo', () => {
  expect(keepInside({ ...middle, x: 1.4, y: -1 })).toEqual({ ...middle, x: 0.9, y: 0.1 })
})

test('a new box looks square on a wide photo', () => {
  const box = squareAt(0.5, 0.5, 0.2, { width: 2000, height: 1000 })
  expect(box.width * 2000).toBeCloseTo(box.height * 1000)
})

test('a box has a smallest and a largest size', () => {
  expect(grow(middle, 0.01).width).toBe(0.04)
  expect(grow(middle, 100).width).toBe(0.9)
})

test('the arrows move it, + and - change its size and other keys do nothing', () => {
  expect(withKey(middle, 'ArrowLeft')?.x).toBeCloseTo(0.49)
  expect(withKey(middle, 'ArrowDown')?.y).toBeCloseTo(0.51)
  expect(withKey(middle, '+')?.width).toBeCloseTo(0.22)
  expect(withKey(middle, '-')?.width).toBeCloseTo(0.2 / 1.1)
  expect(withKey(middle, 'Tab')).toBeNull()
})
