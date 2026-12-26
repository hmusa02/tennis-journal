import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { formatDate, today } from './dates'

const ORIGINAL_TZ = process.env.TZ

afterEach(() => {
  vi.useRealTimers()
  if (ORIGINAL_TZ === undefined) delete process.env.TZ
  else process.env.TZ = ORIGINAL_TZ
})

describe.each(['Europe/Sarajevo', 'America/Los_Angeles', 'Pacific/Auckland', 'UTC'])('in %s', (zone) => {
  beforeEach(() => {
    process.env.TZ = zone
    vi.useFakeTimers()
  })

  it('today is the local date just before and just after midnight', () => {
    vi.setSystemTime(new Date(2027, 0, 9, 23, 59))
    expect(today()).toBe('2027-01-09')

    vi.setSystemTime(new Date(2027, 0, 10, 0, 1))
    expect(today()).toBe('2027-01-10')
  })

  it('shows a date as the same day', () => {
    expect(formatDate('2027-01-15')).toBe('15 Jan 2027')
  })
})

it('the timezone of these tests really changes', () => {
  process.env.TZ = 'America/Los_Angeles'
  expect(new Date(2027, 0, 1).getTimezoneOffset()).toBe(480)
  process.env.TZ = 'UTC'
  expect(new Date(2027, 0, 1).getTimezoneOffset()).toBe(0)
})
