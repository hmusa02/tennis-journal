import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { today } from '../dates'
import * as api from '../services/api'
import { useAuthStore } from '../stores/authStore'
import MatchFormPage from './MatchFormPage'

const OPPONENTS = [
  { id: 1, name: 'Ana' },
  { id: 2, name: 'Marko' },
]
const COURTS = [
  { id: 3, name: 'City', surface: 'clay' },
  { id: 4, name: 'Club', surface: 'hard' },
]
const TAGS = [
  { id: 5, name: 'league' },
  { id: 6, name: 'serve' },
  { id: 7, name: 'windy' },
]
const MATCH = {
  id: 9,
  match_date: '2026-12-20',
  score: '6-4 6-4',
  notes: 'Good serve.',
  status: 'played',
  opponent: OPPONENTS[1],
  court: COURTS[0],
  tags: [TAGS[0], TAGS[1]],
}
const MATCH_BODY = {
  opponent_id: 2,
  court_id: 3,
  match_date: '2026-12-20',
  score: '6-4 6-4',
  tag_ids: [5, 6],
  notes: 'Good serve.',
}

function refusal(status, message, fields = {}) {
  return Object.assign(new Error(message), { status, fields })
}

// A list that remembers what is added to it, like the API does.
function stubList(resource, items) {
  const server = [...items]
  vi.spyOn(resource, 'list').mockImplementation(async () => [...server])
  vi.spyOn(resource, 'create').mockImplementation(async (_token, body) => {
    const item = { id: 50, ...body }
    server.push(item)
    return item
  })
}

function renderAt(path) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/" element={<p>Match list</p>} />
        <Route path="/matches/new" element={<MatchFormPage />} />
        <Route path="/matches/:id/edit" element={<MatchFormPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

const field = (label) => screen.getByLabelText(label)
const type = (label, value) => fireEvent.change(field(label), { target: { value } })
const click = (name) => fireEvent.click(screen.getByRole('button', { name }))
const form = (name) => within(screen.getByRole('form', { name }))
const findSave = () => screen.findByRole('button', { name: 'Save match' })
const findList = () => screen.findByText('Match list')

async function openNew() {
  renderAt('/matches/new')
  await findSave()
}

async function openEdit() {
  renderAt('/matches/9/edit')
  await findSave()
}

beforeEach(() => {
  useAuthStore.setState({ token: null })
  useAuthStore.setState({ token: 'abc' })
  stubList(api.opponents, OPPONENTS)
  stubList(api.courts, COURTS)
  stubList(api.tags, TAGS)
  vi.spyOn(api.matches, 'list').mockResolvedValue([])
  vi.spyOn(api.matches, 'get').mockResolvedValue(MATCH)
  vi.spyOn(api.matches, 'create').mockResolvedValue(MATCH)
  vi.spyOn(api.matches, 'update').mockResolvedValue(MATCH)
  vi.spyOn(api.matches, 'remove').mockResolvedValue(null)
})

describe('loading', () => {
  it('shows a loading state before the form', async () => {
    renderAt('/matches/new')
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')
    expect(screen.queryByRole('button', { name: 'Save match' })).not.toBeInTheDocument()

    await findSave()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it.each([
    ['opponents', () => api.opponents.list],
    ['courts', () => api.courts.list],
    ['tags', () => api.tags.list],
    ['match', () => api.matches.get],
  ])('"Try again" recovers when the %s cannot be loaded', async (_name, call) => {
    call().mockRejectedValueOnce(new Error('Could not reach the server'))
    renderAt('/matches/9/edit')
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(screen.queryByRole('button', { name: 'Save match' })).not.toBeInTheDocument()

    click('Try again')

    await findSave()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it.each([404, 422])('a %s for the match shows "Match not found"', async (status) => {
    api.matches.get.mockRejectedValue(refusal(status, 'Refused'))
    renderAt('/matches/9/edit')

    expect(await screen.findByRole('heading', { name: 'Match not found' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('link', { name: 'Back to matches' }))
    await findList()
  })
})

describe('adding a match', () => {
  it('starts with today and nothing else', async () => {
    await openNew()

    expect(field('Date')).toHaveValue(today())
    for (const label of ['Opponent', 'Court', 'Score', 'Notes']) expect(field(label)).toHaveValue('')
    for (const { name } of TAGS) expect(field(name)).not.toBeChecked()
    expect(screen.getByRole('option', { name: 'City (Clay)' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete match' })).not.toBeInTheDocument()
  })

  it('sends every field with several tags and returns to the list', async () => {
    await openNew()
    type('Opponent', '2')
    type('Court', '3')
    type('Date', '2026-12-20')
    type('Score', '6-4 6-4')
    type('Notes', 'Good serve.')
    fireEvent.click(field('league'))
    fireEvent.click(field('serve'))

    click('Save match')
    expect(screen.getByRole('button', { name: 'Saving…' })).toBeDisabled()

    await findList()
    expect(api.matches.create).toHaveBeenCalledExactlyOnceWith('abc', MATCH_BODY)
  })

  it('a planned match has no score', async () => {
    await openNew()
    type('Opponent', '1')
    type('Court', '4')
    click('Save match')

    await findList()
    expect(api.matches.create).toHaveBeenCalledWith('abc', {
      opponent_id: 1,
      court_id: 4,
      match_date: today(),
      score: null,
      tag_ids: [],
      notes: null,
    })
  })

  it('needs an opponent, a court and a date', async () => {
    await openNew()

    for (const label of ['Opponent', 'Court', 'Date']) expect(field(label)).toBeRequired()
    click('Save match')
    expect(api.matches.create).not.toHaveBeenCalled()
  })

  it('shows a 422 under its field and keeps what was typed', async () => {
    api.matches.create.mockRejectedValue(refusal(422, 'Bad score', { score: 'Bad score' }))
    await openNew()
    type('Opponent', '1')
    type('Court', '3')
    type('Score', '6:4')
    type('Notes', 'Long story')
    click('Save match')

    expect(await screen.findByRole('alert')).toHaveTextContent('Bad score')
    expect(field('Score')).toHaveAccessibleDescription(/Bad score/)
    expect(field('Score')).toHaveFocus()
    expect(field('Score')).toHaveValue('6:4')
    expect(field('Notes')).toHaveValue('Long story')
  })

  it('shows any other error above the buttons', async () => {
    api.matches.create.mockRejectedValue(new Error('Could not reach the server'))
    await openNew()
    type('Opponent', '1')
    type('Court', '3')
    click('Save match')

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(await findSave()).toBeEnabled()
  })
})

describe('"+ New"', () => {
  it('adds and selects an opponent, and keeps the typed notes', async () => {
    await openNew()
    type('Notes', 'Typed before')

    click('New opponent')
    type('New opponent name', 'Lejla')
    click('Add opponent')

    await waitFor(() => expect(field('Opponent')).toHaveDisplayValue('Lejla'))
    expect(api.opponents.create).toHaveBeenCalledWith('abc', { name: 'Lejla' })
    expect(field('Notes')).toHaveValue('Typed before')
    expect(screen.queryByRole('form', { name: 'New opponent' })).not.toBeInTheDocument()
    expect(api.matches.create).not.toHaveBeenCalled()
  })

  it('adds and selects a court with its surface', async () => {
    await openNew()

    click('New court')
    type('New court name', 'Park')
    type('Surface', 'grass')
    click('Add court')

    await waitFor(() => expect(field('Court')).toHaveDisplayValue('Park (Grass)'))
    expect(api.courts.create).toHaveBeenCalledWith('abc', { name: 'Park', surface: 'grass' })
  })

  it('adds a tag, next to the ones already chosen', async () => {
    await openNew()
    fireEvent.click(field('serve'))

    click('New tag')
    type('New tag name', 'nerves')
    click('Add tag')

    expect(await screen.findByLabelText('nerves')).toBeChecked()
    expect(field('serve')).toBeChecked()
    expect(field('league')).not.toBeChecked()
  })

  it('is a form of its own, so Enter never saves the match', async () => {
    await openNew()
    click('New opponent')

    const input = field('New opponent name')
    expect(input.form).toHaveAccessibleName('New opponent')
    expect(field('Score').form).toHaveAccessibleName('Match')

    type('New opponent name', 'Lejla')
    fireEvent.submit(input.form)
    await waitFor(() => expect(field('Opponent')).toHaveDisplayValue('Lejla'))
    expect(api.matches.create).not.toHaveBeenCalled()
  })

  it('shows a 409 in its own form', async () => {
    api.opponents.create.mockRejectedValue(refusal(409, 'You already have an opponent with this name'))
    await openNew()

    click('New opponent')
    type('New opponent name', 'ana')
    click('Add opponent')

    expect(await form('New opponent').findByRole('alert')).toHaveTextContent(
      'You already have an opponent with this name',
    )
    expect(field('New opponent name')).toHaveValue('ana')
  })

  it('"Cancel" closes it and adds nothing', async () => {
    await openNew()

    click('New opponent')
    fireEvent.click(form('New opponent').getByRole('button', { name: 'Cancel' }))

    expect(screen.queryByRole('form', { name: 'New opponent' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New opponent' })).toHaveFocus()
    expect(api.opponents.create).not.toHaveBeenCalled()
  })

  it('is open from the start when there are no opponents or courts', async () => {
    stubList(api.opponents, [])
    stubList(api.courts, [])
    stubList(api.tags, [])
    await openNew()

    expect(screen.getByRole('form', { name: 'New opponent' })).toBeInTheDocument()
    expect(screen.getByRole('form', { name: 'New court' })).toBeInTheDocument()
    expect(screen.queryByRole('form', { name: 'New tag' })).not.toBeInTheDocument()
  })
})

describe('editing a match', () => {
  it('is filled in, and saving without a change sends the same match', async () => {
    await openEdit()

    expect(api.matches.get).toHaveBeenCalledWith('abc', '9')
    expect(field('Opponent')).toHaveDisplayValue('Marko')
    expect(field('league')).toBeChecked()
    expect(field('windy')).not.toBeChecked()

    click('Save match')

    await findList()
    expect(api.matches.update).toHaveBeenCalledExactlyOnceWith('abc', 9, MATCH_BODY)
  })

  it('can clear the score, the notes and the tags', async () => {
    await openEdit()
    type('Score', '')
    type('Notes', '')
    fireEvent.click(field('league'))
    fireEvent.click(field('serve'))

    click('Save match')

    await findList()
    expect(api.matches.update).toHaveBeenCalledWith('abc', 9, {
      ...MATCH_BODY,
      score: null,
      notes: null,
      tag_ids: [],
    })
  })
})

describe('deleting a match', () => {
  const question = 'Delete the match against Marko on 20 Dec 2026?'

  it('asks first, and "Cancel" keeps the match', async () => {
    await openEdit()

    click('Delete match')
    expect(screen.getByText(question)).toBeInTheDocument()
    fireEvent.click(within(screen.getByRole('group', { name: question })).getByRole('button', { name: 'Cancel' }))

    expect(api.matches.remove).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: 'Delete match' })).toBeInTheDocument()
  })

  it('deletes after the confirmation and returns to the list', async () => {
    await openEdit()

    click('Delete match')
    click('Delete')

    await findList()
    expect(api.matches.remove).toHaveBeenCalledExactlyOnceWith('abc', 9)
  })

  it('shows why a delete failed', async () => {
    api.matches.remove.mockRejectedValue(new Error('Could not reach the server'))
    await openEdit()

    click('Delete match')
    click('Delete')

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
  })
})
