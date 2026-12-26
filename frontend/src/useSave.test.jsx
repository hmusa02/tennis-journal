import { act, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { useSave } from './useSave'

function TestForm({ save }) {
  const { handleSubmit } = useSave(save, [])
  return <form aria-label="Test" onSubmit={handleSubmit} />
}

function submit() {
  const event = new Event('submit', { bubbles: true, cancelable: true })
  screen.getByRole('form').dispatchEvent(event)
}

it('saves once when a second tap comes before the button is disabled', async () => {
  const save = vi.fn(async () => {})
  render(<TestForm save={save} />)

  // Both in one act(), so nothing is rendered between them.
  await act(async () => {
    submit()
    submit()
  })
  expect(save).toHaveBeenCalledOnce()

  await act(async () => submit())
  expect(save).toHaveBeenCalledTimes(2)
})
