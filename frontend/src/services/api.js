// The only module that talks to the backend.

const NETWORK_ERROR = 'Could not reach the server'

let onUnauthorized = () => {}

// Called when the server refuses a token. The auth store sets it to its logout.
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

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
  if (Array.isArray(body?.detail)) return body.detail.map((error) => error.msg).join('. ')
  return `Request failed (${status})`
}

// The first message per field of a 422, for example { score: 'Score must be…' }.
// `loc` is ['body', field, …]; for a list like tag_ids an index follows.
function fieldErrors(body) {
  if (!Array.isArray(body?.detail)) return {}
  const fields = {}
  for (const { loc, msg } of body.detail) {
    if (loc?.[0] === 'body' && loc[1] !== undefined) fields[loc[1]] ??= msg
  }
  return fields
}

export async function request(path, { method = 'GET', body, token } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${baseUrl()}${path}`, { method, headers, body: JSON.stringify(body) })
  } catch {
    throw new Error(NETWORK_ERROR)
  }

  // Without a token a 401 is a failed login, not an expired session.
  if (response.status === 401 && token) onUnauthorized()

  const data = await readJson(response)
  if (!response.ok) {
    const error = new Error(errorMessage(data, response.status))
    error.status = response.status
    error.fields = fieldErrors(data)
    throw error
  }
  return data
}

export function register(credentials) {
  return request('/auth/register', { method: 'POST', body: credentials })
}

export function login(credentials) {
  return request('/auth/login', { method: 'POST', body: credentials })
}

export function getMe(token) {
  return request('/auth/me', { token })
}

// The same five calls for opponents, courts, tags and matches.
function resource(path) {
  // An id can come from the address bar, so it must stay one part of the path.
  const itemPath = (id) => `${path}/${encodeURIComponent(id)}`
  return {
    list: (token) => request(path, { token }),
    get: (token, id) => request(itemPath(id), { token }),
    create: (token, body) => request(path, { method: 'POST', body, token }),
    update: (token, id, body) => request(itemPath(id), { method: 'PUT', body, token }),
    remove: (token, id) => request(itemPath(id), { method: 'DELETE', token }),
  }
}

export const opponents = resource('/opponents')
export const courts = resource('/courts')
export const tags = resource('/tags')
export const matches = resource('/matches')

export function ask(token, question) {
  return request('/ask', { method: 'POST', body: { question }, token })
}
