import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { getHealth } from '../services/api'
import HealthPage from './HealthPage'

vi.mock('../services/api', () => ({ getHealth: vi.fn() }))

describe('HealthPage', () => {
  it('shows a loading state while the API call is pending', () => {
    getHealth.mockReturnValue(new Promise(() => {}))

    render(<HealthPage />)

    expect(screen.getByRole('status')).toHaveTextContent('Checking API…')
  })

  it('shows "API: ok" when the call succeeds', async () => {
    getHealth.mockResolvedValue({ status: 'ok' })

    render(<HealthPage />)

    expect(await screen.findByText('API: ok')).toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('shows the error message when the call fails', async () => {
    getHealth.mockRejectedValue(new Error('Database unavailable'))

    render(<HealthPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent('API error: Database unavailable')
    expect(screen.queryByText('API: ok')).not.toBeInTheDocument()
  })
})
