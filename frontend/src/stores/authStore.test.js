import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AUTH_STORAGE_KEY, useAuthStore } from './authStore'

const CREDENTIALS = { email: 'ana@example.com', password: 'tennis-demo' }
const USER = { id: 1, email: 'ana@example.com' }

// Answers each request with the next [status, body]; returns the requested paths.
function stubResponses(...responses) {
  const paths = []
  vi.stubGlobal('fetch', async (url) => {
    paths.push(new URL(url).pathname)
    const [status, body] = responses.shift()
    return new Response(JSON.stringify(body), { status })
  })
  return paths
}

function storedState() {
  return JSON.parse(localStorage.getItem(AUTH_STORAGE_KEY))?.state
}

const store = () => useAuthStore.getState()

beforeEach(() => {
  vi.stubEnv('VITE_API_URL', 'http://api.test/api')
  store().logout()
  localStorage.clear()
})

describe('authStore', () => {
  it('login saves the token', async () => {
    stubResponses([200, { access_token: 'abc' }])

    await store().login(CREDENTIALS)

    expect(store().token).toBe('abc')
    expect(storedState()).toEqual({ token: 'abc' })
  })

  it('a failed login saves nothing', async () => {
    stubResponses([401, { detail: 'Invalid email or password' }])

    await expect(store().login(CREDENTIALS)).rejects.toThrow('Invalid email or password')
    expect(store().token).toBeNull()
    expect(localStorage.getItem(AUTH_STORAGE_KEY)).toBeNull()
  })

  it('register creates the account and then logs in', async () => {
    const paths = stubResponses([201, USER], [200, { access_token: 'abc' }])

    await store().register(CREDENTIALS)

    expect(paths).toEqual(['/api/auth/register', '/api/auth/login'])
    expect(store().token).toBe('abc')
  })

  it('a refused registration does not try to log in', async () => {
    const paths = stubResponses([409, { detail: 'Email already registered' }])

    const error = await store().register(CREDENTIALS).catch((e) => e)

    expect(error.message).toBe('Email already registered')
    expect(error.accountCreated).toBeUndefined()
    expect(paths).toEqual(['/api/auth/register'])
  })

  it('marks the error when the account exists but the login failed', async () => {
    stubResponses([201, USER], [503, { detail: 'Database unavailable' }])

    const error = await store().register(CREDENTIALS).catch((e) => e)

    expect(error.message).toBe('Database unavailable')
    expect(error.accountCreated).toBe(true)
  })

  it('loadUser loads the user, and only the token is persisted', async () => {
    stubResponses([200, { access_token: 'abc' }], [200, USER])
    await store().login(CREDENTIALS)

    await store().loadUser()

    expect(store().user).toEqual(USER)
    expect(storedState()).toEqual({ token: 'abc' })
  })

  it('logout clears the token and the user', async () => {
    useAuthStore.setState({ token: 'abc', user: USER })

    store().logout()

    expect(store()).toMatchObject({ token: null, user: null })
    expect(storedState()).toEqual({ token: null })
  })

  it('a refused token logs the user out', async () => {
    useAuthStore.setState({ token: 'expired', user: USER })
    stubResponses([401, { detail: 'Invalid or expired token' }])

    await expect(store().loadUser()).rejects.toThrow('Invalid or expired token')
    expect(store()).toMatchObject({ token: null, user: null })
  })

  it('restores a saved token', async () => {
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify({ state: { token: 'saved' }, version: 0 }))

    await useAuthStore.persist.rehydrate()

    expect(store()).toMatchObject({ token: 'saved', user: null })
  })
})
