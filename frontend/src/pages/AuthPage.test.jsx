import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../services/api'
import { useAuthStore } from '../stores/authStore'
import AuthPage from './AuthPage'

vi.mock('../services/api', () => ({
  login: vi.fn(),
  register: vi.fn(),
  getMe: vi.fn(),
  setUnauthorizedHandler: vi.fn(),
}))

const CREDENTIALS = { email: 'ana@example.com', password: 'tennis-demo' }

const passwordInput = () => screen.getByLabelText('Password')
const switchToRegister = () => fireEvent.click(screen.getByRole('button', { name: /no account yet/i }))

function renderPage() {
  render(<AuthPage />, { wrapper: MemoryRouter })
}

function submitCredentials(buttonName) {
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: CREDENTIALS.email } })
  fireEvent.change(passwordInput(), { target: { value: CREDENTIALS.password } })
  fireEvent.click(screen.getByRole('button', { name: buttonName }))
}

beforeEach(() => {
  vi.resetAllMocks()
  useAuthStore.getState().logout()
})

describe('AuthPage', () => {
  it('starts in login mode and toggles to register and back', () => {
    renderPage()
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
    expect(screen.queryByText('At least 8 characters')).not.toBeInTheDocument()

    switchToRegister()
    expect(screen.getByRole('heading', { name: 'Register' })).toBeInTheDocument()
    expect(screen.getByText('At least 8 characters')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /already have an account/i }))
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  })

  it.each(['login', 'register'])('shows and hides the password in %s mode', (mode) => {
    renderPage()
    if (mode === 'register') switchToRegister()
    expect(passwordInput()).toHaveAttribute('type', 'password')

    fireEvent.click(screen.getByRole('button', { name: 'Show password' }))
    expect(passwordInput()).toHaveAttribute('type', 'text')

    fireEvent.click(screen.getByRole('button', { name: 'Hide password' }))
    expect(passwordInput()).toHaveAttribute('type', 'password')
  })

  it('sends the credentials once and shows a loading state', () => {
    api.login.mockReturnValue(new Promise(() => {}))
    renderPage()

    submitCredentials('Log in')

    const button = screen.getByRole('button', { name: 'Logging in…' })
    expect(button).toBeDisabled()
    fireEvent.click(button)
    expect(api.login).toHaveBeenCalledExactlyOnceWith(CREDENTIALS)
  })

  it('registers and then logs in with the same credentials', async () => {
    api.register.mockResolvedValue({ id: 1 })
    api.login.mockResolvedValue({ access_token: 'abc' })
    renderPage()
    switchToRegister()

    submitCredentials('Register')

    await waitFor(() => expect(useAuthStore.getState().token).toBe('abc'))
    expect(api.register).toHaveBeenCalledExactlyOnceWith(CREDENTIALS)
    expect(api.login).toHaveBeenCalledExactlyOnceWith(CREDENTIALS)
  })

  it('shows an error for a wrong password and lets the user try again', async () => {
    api.login.mockRejectedValue(new Error('Invalid email or password'))
    renderPage()

    submitCredentials('Log in')

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
    expect(screen.getByRole('button', { name: 'Log in' })).toBeEnabled()
    expect(passwordInput()).toHaveValue(CREDENTIALS.password)
  })

  it.each(['Email already registered', 'Password must be at least 8 characters'])(
    'shows the server message "%s" when registering',
    async (message) => {
      api.register.mockRejectedValue(new Error(message))
      renderPage()
      switchToRegister()

      submitCredentials('Register')

      expect(await screen.findByRole('alert')).toHaveTextContent(message)
      expect(screen.getByRole('heading', { name: 'Register' })).toBeInTheDocument()
      expect(api.login).not.toHaveBeenCalled()
    },
  )

  it('clears the error when switching mode', async () => {
    api.login.mockRejectedValue(new Error('Invalid email or password'))
    renderPage()
    submitCredentials('Log in')
    await screen.findByRole('alert')

    switchToRegister()

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('switches to login when the account was created but the login failed', async () => {
    api.register.mockResolvedValue({ id: 1 })
    api.login.mockRejectedValue(new Error('Could not reach the server'))
    renderPage()
    switchToRegister()

    submitCredentials('Register')

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server')
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  })
})
