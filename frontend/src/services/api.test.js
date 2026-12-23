import { describe, expect, it, vi } from 'vitest'
import { getHealth, request } from './api'

function jsonResponse(status, body) {
  return new Response(body === undefined ? '' : JSON.stringify(body), { status })
}

function stubFetch(implementation) {
  const fetchMock = vi.fn(implementation)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('api.request', () => {
  it('calls VITE_API_URL + path and returns the parsed JSON', async () => {
    vi.stubEnv('VITE_API_URL', 'http://api.test/api')
    const fetchMock = stubFetch(async () => jsonResponse(200, { status: 'ok' }))

    await expect(getHealth()).resolves.toEqual({ status: 'ok' })
    expect(fetchMock).toHaveBeenCalledWith('http://api.test/api/health')
  })

  it('falls back to /api when VITE_API_URL is empty', async () => {
    vi.stubEnv('VITE_API_URL', '')
    const fetchMock = stubFetch(async () => jsonResponse(200, { status: 'ok' }))

    await request('/health')
    expect(fetchMock).toHaveBeenCalledWith('/api/health')
  })

  it("throws with the server's detail on an error response", async () => {
    stubFetch(async () => jsonResponse(503, { detail: 'Database unavailable' }))

    await expect(request('/health')).rejects.toThrow('Database unavailable')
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
