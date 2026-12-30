import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  ask,
  courts,
  getMe,
  login,
  matches,
  opponents,
  register,
  request,
  setUnauthorizedHandler,
  tags,
} from './api'

const CREDENTIALS = { email: 'ana@example.com', password: 'tennis-demo' }

function jsonResponse(status, body) {
  return new Response(body === undefined ? '' : JSON.stringify(body), { status })
}

function stubFetch(implementation) {
  const fetchMock = vi.fn(implementation)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

beforeEach(() => {
  vi.stubEnv('VITE_API_URL', 'http://api.test/api')
})

describe('api.request', () => {
  it('calls VITE_API_URL + path and returns the parsed JSON', async () => {
    const fetchMock = stubFetch(async () => jsonResponse(200, { status: 'ok' }))

    await expect(request('/health')).resolves.toEqual({ status: 'ok' })
    expect(fetchMock).toHaveBeenCalledWith('http://api.test/api/health', {
      method: 'GET',
      headers: {},
      body: undefined,
    })
  })

  it('falls back to /api when VITE_API_URL is empty', async () => {
    vi.stubEnv('VITE_API_URL', '')
    const fetchMock = stubFetch(async () => jsonResponse(200, { status: 'ok' }))

    await request('/health')
    expect(fetchMock).toHaveBeenCalledWith('/api/health', expect.anything())
  })

  it('returns null for an empty response', async () => {
    stubFetch(async () => new Response(null, { status: 204 }))

    await expect(request('/matches/1', { method: 'DELETE' })).resolves.toBeNull()
  })

  it("throws with the server's detail on an error response", async () => {
    stubFetch(async () => jsonResponse(503, { detail: 'Database unavailable' }))

    await expect(request('/health')).rejects.toThrow('Database unavailable')
  })

  it('throws with the messages of a 422', async () => {
    stubFetch(async () =>
      jsonResponse(422, { detail: [{ msg: 'Email is not valid' }, { msg: 'Password is too short' }] }),
    )

    await expect(request('/x')).rejects.toThrow('Email is not valid. Password is too short')
  })

  it('throws a generic message when the error body has no detail', async () => {
    stubFetch(async () => new Response('<html>Bad gateway</html>', { status: 502 }))

    await expect(request('/health')).rejects.toThrow('Request failed (502)')
  })

  it('throws a readable error when the network fails', async () => {
    stubFetch(async () => {
      throw new TypeError('Failed to fetch')
    })

    await expect(request('/health')).rejects.toThrow('Could not reach the server')
  })
})

describe('auth calls', () => {
  it.each([
    ['register', register, '/auth/register'],
    ['login', login, '/auth/login'],
  ])('%s posts the credentials as JSON, without a token', async (_name, call, path) => {
    const fetchMock = stubFetch(async () => jsonResponse(200, {}))

    await call(CREDENTIALS)

    expect(fetchMock).toHaveBeenCalledWith(`http://api.test/api${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(CREDENTIALS),
    })
  })

  it('getMe sends the bearer token', async () => {
    const fetchMock = stubFetch(async () => jsonResponse(200, { id: 1 }))

    await expect(getMe('abc')).resolves.toEqual({ id: 1 })
    expect(fetchMock).toHaveBeenCalledWith(
      'http://api.test/api/auth/me',
      expect.objectContaining({ headers: { Authorization: 'Bearer abc' } }),
    )
  })
})

describe('error details', () => {
  async function errorOf(status, body) {
    stubFetch(async () => jsonResponse(status, body))
    return request('/matches').catch((error) => error)
  }

  it('gives the first message per field of a 422', async () => {
    const error = await errorOf(422, {
      detail: [
        { loc: ['body', 'score'], msg: 'Bad score' },
        { loc: ['body', 'tag_ids', 0], msg: 'Bad tag' },
        { loc: ['body', 'tag_ids', 1], msg: 'Another bad tag' },
        { loc: ['path', 'match_id'], msg: 'Bad id' },
        { msg: 'No place' },
      ],
    })

    expect(error.status).toBe(422)
    expect(error.fields).toEqual({ score: 'Bad score', tag_ids: 'Bad tag' })
  })

  it('has no fields for other errors', async () => {
    const error = await errorOf(409, { detail: 'Name taken' })

    expect(error).toMatchObject({ status: 409, message: 'Name taken', fields: {} })
  })
})

describe('ask', () => {
  it('posts the question with the bearer token', async () => {
    const fetchMock = stubFetch(async () => jsonResponse(200, { answer: 'Yes', sources: [] }))

    await expect(ask('abc', 'Clay?')).resolves.toEqual({ answer: 'Yes', sources: [] })

    const [url, options] = fetchMock.mock.calls[0]
    expect(url).toBe('http://api.test/api/ask')
    expect(options).toMatchObject({
      method: 'POST',
      headers: { Authorization: 'Bearer abc' },
      body: '{"question":"Clay?"}',
    })
  })
})

describe.each([
  ['opponents', opponents],
  ['courts', courts],
  ['tags', tags],
  ['matches', matches],
])('%s calls', (name, resource) => {
  const url = `http://api.test/api/${name}`
  const body = { name: 'Ana' }

  it.each([
    ['list', () => resource.list('abc'), 'GET', url],
    ['get', () => resource.get('abc', 7), 'GET', `${url}/7`],
    ['create', () => resource.create('abc', body), 'POST', url, body],
    ['update', () => resource.update('abc', 7, body), 'PUT', `${url}/7`, body],
    ['remove', () => resource.remove('abc', 7), 'DELETE', `${url}/7`],
  ])('%s sends the right request with the token', async (_name, call, method, expectedUrl, sent) => {
    const fetchMock = stubFetch(async () => jsonResponse(200, { id: 7 }))

    await expect(call()).resolves.toEqual({ id: 7 })

    expect(fetchMock).toHaveBeenCalledWith(expectedUrl, {
      method,
      headers: {
        ...(sent && { 'Content-Type': 'application/json' }),
        Authorization: 'Bearer abc',
      },
      body: sent && JSON.stringify(sent),
    })
  })
})

describe('401 handling', () => {
  const handler = vi.fn()

  beforeEach(() => {
    handler.mockClear()
    setUnauthorizedHandler(handler)
  })

  afterEach(() => setUnauthorizedHandler(() => {}))

  it('calls the handler when a token is refused', async () => {
    stubFetch(async () => jsonResponse(401, { detail: 'Invalid or expired token' }))

    await expect(getMe('expired')).rejects.toThrow('Invalid or expired token')
    expect(handler).toHaveBeenCalledOnce()
  })

  it('does not call the handler for a wrong password', async () => {
    stubFetch(async () => jsonResponse(401, { detail: 'Invalid email or password' }))

    await expect(login(CREDENTIALS)).rejects.toThrow('Invalid email or password')
    expect(handler).not.toHaveBeenCalled()
  })

  it('does not call the handler for other errors', async () => {
    stubFetch(async () => jsonResponse(503, { detail: 'Database unavailable' }))

    await expect(getMe('abc')).rejects.toThrow('Database unavailable')
    expect(handler).not.toHaveBeenCalled()
  })
})
