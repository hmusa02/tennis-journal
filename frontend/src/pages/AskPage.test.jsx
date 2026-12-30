import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../services/api'
import { useAuthStore } from '../stores/authStore'
import AskPage from './AskPage'

const QUESTION = 'What do I struggle with on clay?'
const SOURCES = [
  {
    id: 7,
    match_date: '2026-12-20',
    score: '4-6 3-6',
    notes: 'Slid late into wide balls.',
    status: 'played',
    opponent: { id: 1, name: 'Ana' },
    court: { id: 1, name: 'City', surface: 'clay' },
    tags: [],
  },
  {
    id: 8,
    match_date: '2027-01-15',
    score: null,
    notes: null,
    status: 'planned',
    opponent: { id: 2, name: 'Marko' },
    court: { id: 1, name: 'City', surface: 'clay' },
    tags: [],
  },
]

const renderPage = () => render(<AskPage />, { wrapper: MemoryRouter })
const questionBox = () => screen.getByLabelText('Your question')
const askButton = () => screen.getByRole('button', { name: 'Ask' })

function askQuestion(question = QUESTION) {
  fireEvent.change(questionBox(), { target: { value: question } })
  fireEvent.click(askButton())
}

function refusal(status, message, fields = {}) {
  return Object.assign(new Error(message), { status, fields })
}

beforeEach(() => {
  useAuthStore.setState({ token: null })
  useAuthStore.setState({ token: 'abc' })
})

describe('AskPage', () => {
  it('starts with an empty question and says where the data goes', () => {
    renderPage()

    expect(questionBox()).toHaveValue('')
    expect(questionBox()).toHaveAttribute('maxlength', '500')
    expect(askButton()).toBeDisabled()
    expect(screen.getByText(/sent to Claude, an AI service by Anthropic/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Matches used' })).not.toBeInTheDocument()
  })

  it('cannot send a blank question', () => {
    renderPage()

    fireEvent.change(questionBox(), { target: { value: '   ' } })

    expect(askButton()).toBeDisabled()
  })

  it('shows loading, then the answer and its sources as links', async () => {
    const ask = vi.spyOn(api, 'ask').mockResolvedValue({ answer: 'You slide late.', sources: SOURCES })
    renderPage()

    askQuestion()
    expect(screen.getByRole('status')).toHaveTextContent('Looking through your matches…')
    expect(askButton()).toBeDisabled()

    expect(await screen.findByText('You slide late.')).toBeInTheDocument()
    expect(ask).toHaveBeenCalledExactlyOnceWith('abc', QUESTION)
    const links = within(screen.getByRole('list', { name: 'Matches used' })).getAllByRole('link')
    expect(links.map((link) => link.getAttribute('href'))).toEqual(['/matches/7/edit', '/matches/8/edit'])
    expect(screen.queryByText('Looking through your matches…')).not.toBeInTheDocument()
    expect(askButton()).toBeEnabled()
  })

  it('shows only the message when nothing was found', async () => {
    vi.spyOn(api, 'ask').mockResolvedValue({ answer: 'I found nothing about this.', sources: [] })
    renderPage()

    askQuestion()

    expect(await screen.findByText('I found nothing about this.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Matches used' })).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it.each([
    [429, 'You have reached the daily limit of questions (20). Try again tomorrow.'],
    [502, 'Your question could not be answered right now. Please try again later.'],
    [503, 'Asking questions is not set up on this server'],
    [undefined, 'Could not reach the server'],
  ])('shows the message of a %s and keeps the question', async (status, message) => {
    vi.spyOn(api, 'ask').mockRejectedValue(refusal(status, message))
    renderPage()

    askQuestion()

    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(questionBox()).toHaveValue(QUESTION)
    expect(askButton()).toBeEnabled()
  })

  it('shows a refused question at the text box', async () => {
    const message = 'String should have at least 3 characters'
    vi.spyOn(api, 'ask').mockRejectedValue(refusal(422, message, { question: message }))
    renderPage()

    askQuestion('ab')

    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(questionBox()).toHaveAttribute('aria-invalid', 'true')
  })

  it('shows the answer as text, never as HTML', async () => {
    const answer = '<img src=x onerror="alert(1)">'
    vi.spyOn(api, 'ask').mockResolvedValue({ answer, sources: [] })
    renderPage()

    askQuestion()

    expect(await screen.findByText(answer)).toBeInTheDocument()
    expect(document.querySelector('img')).toBeNull()
  })

  it('shows no bold marks, and keeps lines and single asterisks', async () => {
    const answer = '**Movement:** you slide late.\n- 2 * 6-4\n- **Serve**: double faults **'
    vi.spyOn(api, 'ask').mockResolvedValue({ answer, sources: [] })
    renderPage()

    askQuestion()

    const text = await screen.findByText(/Movement/)
    expect(text.textContent).toBe('Movement: you slide late.\n- 2 * 6-4\n- Serve: double faults ')
  })

  it('still shows the question and the answer after leaving the page and coming back', async () => {
    vi.spyOn(api, 'ask').mockResolvedValue({ answer: 'You slide late.', sources: SOURCES })
    const { unmount } = renderPage()
    askQuestion()
    await screen.findByText('You slide late.')

    unmount()
    renderPage()

    expect(questionBox()).toHaveValue(QUESTION)
    expect(screen.getByText('You slide late.')).toBeInTheDocument()
  })
})
