import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../services/api'
import { useAuthStore } from '../stores/authStore'
import MatchListPage from './MatchListPage'

const PLAYED = {
  id: 7,
  match_date: '2026-12-20',
  score: '6-4 3-6 7-6(5)',
  notes: 'Stayed calm.\nServed well.',
  status: 'played',
  opponent: { id: 1, name: 'Ana' },
  court: { id: 1, name: 'City', surface: 'clay' },
  tags: [
    { id: 1, name: 'league' },
    { id: 2, name: 'serve' },
  ],
}
const PLANNED = {
  id: 8,
  match_date: '2027-01-15',
  score: null,
  notes: null,
  status: 'planned',
  opponent: { id: 2, name: 'Marko' },
  court: { id: 2, name: 'Club', surface: 'hard' },
  tags: [],
}

const renderPage = () => render(<MatchListPage />, { wrapper: MemoryRouter })
const cards = async () => within(await screen.findByRole('list', { name: 'Matches' })).findAllByRole('link')

beforeEach(() => {
  useAuthStore.setState({ token: null })
  useAuthStore.setState({ token: 'abc' })
})

describe('MatchListPage', () => {
  it('shows loading, then the empty state with a link to the form', async () => {
    vi.spyOn(api.matches, 'list').mockResolvedValue([])
    renderPage()
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')

    expect(await screen.findByText('No matches yet')).toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Add your first match' })).toHaveAttribute('href', '/matches/new')
  })

  it('shows an error, and "Try again" recovers', async () => {
    vi.spyOn(api.matches, 'list')
      .mockResolvedValue([PLAYED])
      .mockRejectedValueOnce(new Error('Could not reach the server'))
    renderPage()
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(screen.queryByText('No matches yet')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    expect(await cards()).toHaveLength(1)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('keeps the order of the server and links each card to its form', async () => {
    vi.spyOn(api.matches, 'list').mockResolvedValue([PLANNED, PLAYED])
    renderPage()

    const hrefs = (await cards()).map((card) => card.getAttribute('href'))
    expect(hrefs).toEqual(['/matches/8/edit', '/matches/7/edit'])
    expect(screen.getByRole('link', { name: 'Add match' })).toHaveAttribute('href', '/matches/new')
  })

  it('a played match shows its score, tags and a preview of the notes', async () => {
    vi.spyOn(api.matches, 'list').mockResolvedValue([PLAYED])
    renderPage()

    const [card] = await cards()
    for (const text of ['20 Dec 2026', 'Played', 'Ana', '6-4 3-6 7-6(5)', 'City', 'Clay']) {
      expect(within(card).getByText(text)).toBeInTheDocument()
    }
    const tags = within(card).getByRole('list', { name: 'Tags' })
    expect(within(tags).getAllByRole('listitem').map((tag) => tag.textContent)).toEqual(['league', 'serve'])
    // The two-line limit is CSS, so it is checked in a real browser.
    expect(within(card).getByText('Stayed calm. Served well.')).toHaveClass('match-notes')
  })

  it('a planned match has no score, tags or notes', async () => {
    vi.spyOn(api.matches, 'list').mockResolvedValue([PLANNED])
    renderPage()

    const [card] = await cards()
    expect(card).toHaveTextContent(/^15 Jan 2027PlannedMarkoClub Hard$/)
    expect(within(card).queryByRole('list')).not.toBeInTheDocument()
    expect(card.querySelector('.match-notes')).toBeNull()
  })
})
