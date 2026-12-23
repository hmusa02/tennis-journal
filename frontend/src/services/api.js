// The only module that talks to the backend. Phase 3 adds the bearer token
// and the 401 handler here.

const NETWORK_ERROR = 'Could not reach the server'

function baseUrl() {
  return import.meta.env.VITE_API_URL || '/api'
}

async function readJson(response) {
  const text = await response.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function errorMessage(body, status) {
  if (typeof body?.detail === 'string') return body.detail
  return `Request failed (${status})`
}

export async function request(path) {
  let response
  try {
    response = await fetch(`${baseUrl()}${path}`)
  } catch {
    throw new Error(NETWORK_ERROR)
  }

  const body = await readJson(response)
  if (!response.ok) throw new Error(errorMessage(body, response.status))
  return body
}

export function getHealth() {
  return request('/health')
}
