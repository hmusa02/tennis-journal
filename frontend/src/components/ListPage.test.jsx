import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import CourtsPage from '../pages/CourtsPage'
import OpponentsPage from '../pages/OpponentsPage'
import TagsPage from '../pages/TagsPage'
import * as api from '../services/api'
import { useAuthStore } from '../stores/authStore'

const PAGES = [
  { title: 'Opponents', singular: 'opponent', Page: OpponentsPage, resource: api.opponents, extra: {} },
  { title: 'Courts', singular: 'court', Page: CourtsPage, resource: api.courts, extra: { surface: 'clay' } },
  { title: 'Tags', singular: 'tag', Page: TagsPage, resource: api.tags, extra: {} },
]

function refusal(message, fields = {}) {
  return Object.assign(new Error(message), { fields })
}

const button = (name) => screen.getByRole('button', { name })
const click = (name) => fireEvent.click(button(name))
const form = (name) => within(screen.getByRole('form', { name }))
const type = (element, value) => fireEvent.change(element, { target: { value } })

beforeEach(() => {
  // A new token also empties the stores, which live longer than one test.
  useAuthStore.setState({ token: null })
  useAuthStore.setState({ token: 'abc' })
})

describe.each(PAGES)('$title page', ({ title, singular, Page, resource, extra }) => {
  const FIRST = { id: 1, name: 'first', ...extra }
  const SECOND = { id: 2, name: 'second', ...extra }
  let server

  // The list as the server has it; the calls change it like the API does.
  function stubServer(items) {
    server = [...items]
    vi.spyOn(resource, 'list').mockImplementation(async () => [...server])
    vi.spyOn(resource, 'create').mockImplementation(async (_token, body) => {
      const item = { id: 9, ...body }
      server.push(item)
      return item
    })
    vi.spyOn(resource, 'update').mockImplementation(async (_token, id, body) => {
      server = server.map((item) => (item.id === id ? { id, ...body } : item))
      return { id, ...body }
    })
    vi.spyOn(resource, 'remove').mockImplementation(async (_token, id) => {
      server = server.filter((item) => item.id !== id)
      return null
    })
  }

  async function renderWith(...items) {
    stubServer(items)
    render(<Page />)
    if (items.length > 0) await screen.findByRole('list', { name: title })
  }

  function fillAdd(name) {
    type(form(`Add ${singular}`).getByLabelText('Name'), name)
    if (extra.surface) type(form(`Add ${singular}`).getByLabelText('Surface'), extra.surface)
  }

  const rows = () => screen.getAllByRole('listitem')

  it('shows loading, then the empty state', async () => {
    await renderWith()
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')

    expect(
      await screen.findByText(`No ${title.toLowerCase()} yet. Add your first ${singular} above.`),
    ).toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('shows an error, and "Try again" recovers', async () => {
    stubServer([FIRST])
    resource.list.mockRejectedValueOnce(new Error('Could not reach the server'))
    render(<Page />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(screen.queryByText(/^No .* yet/)).not.toBeInTheDocument()

    click('Try again')

    expect(await screen.findByText('first')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('adds an item and clears the form', async () => {
    await renderWith(FIRST)

    fillAdd('new one')
    click(`Add ${singular}`)

    expect(await screen.findByText('new one')).toBeInTheDocument()
    expect(resource.create).toHaveBeenCalledWith('abc', { name: 'new one', ...extra })
    await waitFor(() => expect(form(`Add ${singular}`).getByLabelText('Name')).toHaveValue(''))
  })

  it('saves once when the button is tapped twice', async () => {
    await renderWith(FIRST)
    fillAdd('new one')

    click(`Add ${singular}`)
    expect(button('Saving…')).toBeDisabled()
    click('Saving…')

    await screen.findByText('new one')
    expect(resource.create).toHaveBeenCalledOnce()
  })

  it('keeps the typed text and shows a 409 in the form', async () => {
    await renderWith(FIRST)
    resource.create.mockRejectedValue(refusal(`You already have this ${singular}`))

    fillAdd('first')
    click(`Add ${singular}`)

    const add = form(`Add ${singular}`)
    expect(await add.findByRole('alert')).toHaveTextContent(`You already have this ${singular}`)
    expect(add.getByLabelText('Name')).toHaveValue('first')
  })

  it('shows a 422 under its field', async () => {
    await renderWith(FIRST)
    resource.create.mockRejectedValue(refusal('Too long', { name: 'Too long' }))

    fillAdd('x')
    click(`Add ${singular}`)

    expect(await screen.findByRole('alert')).toHaveTextContent('Too long')
    const input = form(`Add ${singular}`).getByLabelText('Name')
    expect(input).toBeInvalid()
    expect(input).toHaveAccessibleDescription('Too long')
    expect(input).toHaveFocus()
  })

  it('edits one row at a time and saves it', async () => {
    await renderWith(FIRST, SECOND)

    click('Edit first')
    click('Edit second')
    expect(screen.queryByRole('form', { name: 'Edit first' })).not.toBeInTheDocument()
    const edit = form('Edit second')
    expect(edit.getByLabelText('Name')).toHaveValue('second')
    expect(edit.getByLabelText('Name')).toHaveFocus()

    type(edit.getByLabelText('Name'), 'renamed')
    click('Save')

    expect(await screen.findByText('renamed')).toBeInTheDocument()
    expect(resource.update).toHaveBeenCalledWith('abc', 2, { name: 'renamed', ...extra })
    await waitFor(() => expect(button('Edit renamed')).toHaveFocus())
  })

  it('"Cancel" while editing changes nothing', async () => {
    await renderWith(FIRST)

    click('Edit first')
    type(form('Edit first').getByLabelText('Name'), 'changed')
    click('Cancel')

    expect(screen.getByText('first')).toBeInTheDocument()
    expect(resource.update).not.toHaveBeenCalled()
  })

  it('asks before deleting, and "Cancel" keeps the item', async () => {
    await renderWith(FIRST)

    click('Delete first')
    expect(screen.getByText(/^Delete first\?/)).toBeInTheDocument()
    expect(button('Cancel')).toHaveFocus()
    click('Cancel')

    expect(resource.remove).not.toHaveBeenCalled()
    expect(screen.getByText('first')).toBeInTheDocument()
    expect(button('Delete first')).toHaveFocus()
  })

  it('deletes after the confirmation', async () => {
    await renderWith(FIRST, SECOND)

    click('Delete first')
    click('Delete')
    expect(button('Deleting…')).toBeDisabled()
    expect(button('Cancel')).toBeDisabled()

    await waitFor(() => expect(rows()).toHaveLength(1))
    expect(resource.remove).toHaveBeenCalledWith('abc', 1)
    expect(rows()[0]).toHaveTextContent('second')
  })

  it('a refused delete shows the reason in that row and keeps the item', async () => {
    const message = `This ${singular} has matches and cannot be deleted`
    await renderWith(FIRST, SECOND)
    resource.remove.mockRejectedValue(refusal(message))

    click('Delete first')
    click('Delete')

    expect(await within(rows()[0]).findByRole('alert')).toHaveTextContent(message)
    expect(rows()[0]).toHaveTextContent('first')

    click('Close')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(button('Delete first')).toBeInTheDocument()
  })
})

describe('what differs', () => {
  it('a court shows its surface, and it can be changed', async () => {
    vi.spyOn(api.courts, 'list').mockResolvedValue([{ id: 1, name: 'City', surface: 'clay' }])
    vi.spyOn(api.courts, 'update').mockResolvedValue({})
    render(<CourtsPage />)
    expect(await screen.findByRole('listitem')).toHaveTextContent('Clay')

    click('Edit City')
    type(form('Edit City').getByLabelText('Surface'), 'grass')
    click('Save')

    expect(api.courts.update).toHaveBeenCalledWith('abc', 1, { name: 'City', surface: 'grass' })
    await waitFor(() => expect(button('Edit City')).toBeInTheDocument())
  })

  it('deleting a tag warns that it disappears from the matches', async () => {
    vi.spyOn(api.tags, 'list').mockResolvedValue([{ id: 1, name: 'serve' }])
    render(<TagsPage />)
    await screen.findByText('serve')

    click('Delete serve')

    expect(
      screen.getByText('Delete serve? It will also be removed from your matches.'),
    ).toBeInTheDocument()
  })
})
