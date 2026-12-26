import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuthStore } from './authStore'
import { createListStore } from './createListStore'

const ANA = { id: 1, name: 'Ana' }
const MARKO = { id: 2, name: 'Marko' }

let resource
let useStore
const store = () => useStore.getState()

// A promise that is settled by hand, for answers that arrive late.
function deferred() {
  let resolve
  const promise = new Promise((settle) => {
    resolve = settle
  })
  return { promise, resolve }
}

beforeEach(() => {
  useAuthStore.setState({ token: 'abc' })
  resource = {
    list: vi.fn(async () => [ANA]),
    get: vi.fn(async () => ANA),
    create: vi.fn(async () => MARKO),
    update: vi.fn(async () => MARKO),
    remove: vi.fn(async () => null),
  }
  useStore = createListStore(resource)
})

describe('load', () => {
  it('shows loading, then the items', async () => {
    expect(store()).toMatchObject({ items: null, loading: false, error: null })

    const loading = store().load()
    expect(store()).toMatchObject({ items: null, loading: true })
    await loading

    expect(resource.list).toHaveBeenCalledWith('abc')
    expect(store()).toMatchObject({ items: [ANA], loading: false, error: null })
  })

  it('a failed load keeps the items already shown, and the next one clears the error', async () => {
    await store().load()
    resource.list.mockRejectedValueOnce(new Error('Could not reach the server'))

    await store().load()
    expect(store()).toMatchObject({
      items: [ANA],
      loading: false,
      error: 'Could not reach the server',
    })

    await store().load()
    expect(store().error).toBeNull()
  })

  it('an older answer never replaces a newer one', async () => {
    const slow = deferred()
    resource.list.mockReturnValueOnce(slow.promise)
    const first = store().load()

    await store().load()
    slow.resolve([MARKO])
    await first

    expect(store().items).toEqual([ANA])
  })
})

describe('changes', () => {
  it.each([
    ['get', () => store().get(1), ['abc', 1], ANA, 0],
    ['create', () => store().create({ name: 'Marko' }), ['abc', { name: 'Marko' }], MARKO, 1],
    ['update', () => store().update(2, { name: 'Marko' }), ['abc', 2, { name: 'Marko' }], MARKO, 1],
    ['remove', () => store().remove(2), ['abc', 2], undefined, 1],
  ])('%s calls the API; a change loads the list again', async (name, call, args, result, loads) => {
    await expect(call()).resolves.toEqual(result)

    expect(resource[name]).toHaveBeenCalledWith(...args)
    expect(resource.list).toHaveBeenCalledTimes(loads)
  })

  it.each([
    ['create', () => store().create({})],
    ['update', () => store().update(1, {})],
    ['remove', () => store().remove(1)],
  ])('a refused %s throws and keeps the list', async (name, call) => {
    await store().load()
    resource[name].mockRejectedValue(new Error('Refused'))

    await expect(call()).rejects.toThrow('Refused')

    expect(store()).toMatchObject({ items: [ANA], error: null })
    expect(resource.list).toHaveBeenCalledOnce()
  })
})

describe('another user', () => {
  it.each([
    ['logout', () => useAuthStore.getState().logout()],
    ['another token', () => useAuthStore.setState({ token: 'xyz' })],
  ])('%s empties the store', async (_name, change) => {
    await store().load()

    change()

    expect(store()).toMatchObject({ items: null, loading: false, error: null })
  })

  it('loading the user does not empty the store', async () => {
    await store().load()

    useAuthStore.setState({ user: { id: 1 } })

    expect(store().items).toEqual([ANA])
  })

  it('an answer that arrives after a logout is ignored', async () => {
    const slow = deferred()
    resource.list.mockReturnValueOnce(slow.promise)
    const loading = store().load()

    useAuthStore.getState().logout()
    slow.resolve([ANA])
    await loading

    expect(store()).toMatchObject({ items: null, loading: false })
  })

  it('does not load after a logout during a change', async () => {
    const slow = deferred()
    resource.create.mockReturnValueOnce(slow.promise)
    const creating = store().create({})

    useAuthStore.getState().logout()
    slow.resolve(ANA)
    await creating

    expect(resource.list).not.toHaveBeenCalled()
    expect(store()).toMatchObject({ items: null, error: null })
  })
})
