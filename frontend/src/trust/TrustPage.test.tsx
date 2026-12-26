import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import measures from '../../../src/lettuce/metrics.json'
import { percent } from '../shared/stages'
import { answerWith } from '../test-helpers'
import { TrustPage } from './TrustPage'

/** The page keeps the number and its sign on one line; the assertion reads that as a plain space. */
const said = (share: number) => percent(share).replace('\u00a0', ' ')

test('it tells the published figures', async () => {
  answerWith(() => measures)
  render(<TrustPage />)
  const title = await screen.findByRole('heading', { level: 1 })
  expect(title).toHaveTextContent(said(measures.accuracy.value))
  expect(title).toHaveTextContent(said(measures.sure.right))
  const [methods] = screen.getAllByRole('table')
  expect(within(methods).getAllByRole('row')).toHaveLength(measures.rows.length + 1)
  expect(within(methods).getByText(/^This network/).closest('tr')).toHaveTextContent(`${(measures.accuracy.value * 100).toFixed(1)} %`)
  for (const { kind } of measures.strangers) expect(screen.getByText(kind)).toBeVisible()
})

test('a failure can be tried again', async () => {
  let works = false
  answerWith(() => (works ? measures : new TypeError('no')))
  render(<TrustPage />)
  expect(await screen.findByRole('alert')).toHaveTextContent('not answering')
  works = true
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByRole('heading', { level: 1 })).toBeVisible()
})
