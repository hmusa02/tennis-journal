import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter, useLocation, useNavigate } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { AUTH_STORAGE_KEY, useAuthStore } from './stores/authStore'

const USER = { id: 1, email: 'ana@example.com' }
const OK_RESPONSES = {
  '/api/auth/me': [200, USER],
  '/api/auth/login': [200, { access_token: 'new-token' }],
  '/api/auth/register': [201, USER],
  '/api/matches': [200, []],
  '/api/tags': [200, []],
}

// Uses the real store and api.js; only fetch is replaced. A response is
// [status, body], or null for a network failure.
function stubServer(responses = {}) {
  vi.stubGlobal('fetch', async (url) => {
    const response = { ...OK_RESPONSES, ...responses }[new URL(url).pathname]
    if (!response) throw new TypeError('Failed to fetch')
    return new Response(JSON.stringify(response[1]), { status: response[0] })
  })
}

function CurrentPath() {
  const navigate = useNavigate()
  return (
    <>
      <p data-testid="path">{useLocation().pathname}</p>
      <button onClick={() => navigate(-1)}>Browser back</button>
    </>
  )
}

function renderAt(path) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
      <CurrentPath />
    </MemoryRouter>,
  )
}

function submitCredentials(buttonName) {
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: USER.email } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'tennis-demo' } })
  fireEvent.click(screen.getByRole('button', { name: buttonName }))
}

const path = () => screen.getByTestId('path').textContent
const storedToken = () => JSON.parse(localStorage.getItem(AUTH_STORAGE_KEY))?.state.token
const findHome = () => screen.findByText('No matches yet')
const findLogin = () => screen.findByRole('heading', { name: 'Log in' })

beforeEach(() => {
  vi.stubEnv('VITE_API_URL', 'http://api.test/api')
  useAuthStore.getState().logout()
  localStorage.clear()
  stubServer()
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
})

describe('logged out', () => {
  it.each(['/', '/ask', '/unknown'])('%s redirects to /login', async (start) => {
    renderAt(start)

    await findLogin()
    expect(path()).toBe('/login')
    expect(screen.queryByText('No matches yet')).not.toBeInTheDocument()
  })

  it('login lands on the home page', async () => {
    renderAt('/login')

    submitCredentials('Log in')

    await findHome()
    expect(path()).toBe('/')
    expect(storedToken()).toBe('new-token')
  })

  it('register lands on the home page', async () => {
    renderAt('/login')
    fireEvent.click(screen.getByRole('button', { name: /no account yet/i }))

    submitCredentials('Register')

    await findHome()
    expect(path()).toBe('/')
  })
})

describe('logged in', () => {
  beforeEach(() => useAuthStore.setState({ token: 'saved-token' }))

  it('shows a loading state, then the home page with the user in the nav bar', async () => {
    renderAt('/')
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')
    expect(screen.queryByText('No matches yet')).not.toBeInTheDocument()

    await findHome()
    expect(screen.getByRole('banner')).toHaveTextContent(USER.email)
  })

  it('links to the four lists and the questions, and marks the current one', async () => {
    renderAt('/')
    await findHome()

    const links = within(screen.getByRole('navigation', { name: 'Main' })).getAllByRole('link')
    expect(links.map((link) => [link.textContent, link.getAttribute('href')])).toEqual([
      ['Matches', '/'],
      ['Opponents', '/opponents'],
      ['Courts', '/courts'],
      ['Tags', '/tags'],
      ['Ask', '/ask'],
    ])
    expect(links.map((link) => link.getAttribute('aria-current'))).toEqual([
      'page',
      null,
      null,
      null,
      null,
    ])

    fireEvent.click(screen.getByRole('link', { name: 'Ask' }))
    expect(screen.getByRole('heading', { name: 'Ask your journal' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ask' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Matches' })).not.toHaveAttribute('aria-current')
  })

  it('a new page starts at the top, and going back keeps the position', async () => {
    renderAt('/')
    await findHome()
    window.scrollTo.mockClear()

    fireEvent.click(screen.getByRole('link', { name: 'Tags' }))
    await screen.findByText(/no tags yet/i)
    expect(window.scrollTo).toHaveBeenCalledExactlyOnceWith(0, 0)

    fireEvent.click(screen.getByRole('button', { name: 'Browser back' }))
    await findHome()
    expect(window.scrollTo).toHaveBeenCalledOnce()
  })

  it.each(['/login', '/unknown'])('%s redirects to the home page', async (start) => {
    renderAt(start)

    await findHome()
    expect(path()).toBe('/')
  })

  it('logout deletes the token and closes the page', async () => {
    renderAt('/')
    await findHome()

    fireEvent.click(screen.getByRole('button', { name: 'Log out' }))

    await findLogin()
    expect(path()).toBe('/login')
    expect(storedToken()).toBeNull()
  })

  it('a refused token leads to /login and is deleted', async () => {
    stubServer({ '/api/auth/me': [401, { detail: 'Invalid or expired token' }] })

    renderAt('/')

    await findLogin()
    expect(path()).toBe('/login')
    expect(storedToken()).toBeNull()
  })

  it('keeps the token when the server is down, and "Try again" recovers', async () => {
    stubServer({ '/api/auth/me': null })
    renderAt('/')
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(useAuthStore.getState().token).toBe('saved-token')

    stubServer()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    await findHome()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
