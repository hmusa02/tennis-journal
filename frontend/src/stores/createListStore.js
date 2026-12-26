import { create } from 'zustand'
import { useAuthStore } from './authStore'

const EMPTY = { items: null, loading: false, error: null }

const currentToken = () => useAuthStore.getState().token

// A store for one list of the user's data. `items` is null until the first
// answer arrives. `resource` is one of the resources in api.js.
//
// create, update and remove throw when the API refuses the change, so the
// form can show why. After a change the list is loaded again, because the
// server sorts it.
export function createListStore(resource) {
  // Only the newest load may write its answer.
  let latestLoad = 0

  const useStore = create((set, get) => ({
    ...EMPTY,

    load: async () => {
      const token = currentToken()
      if (!token) return // logged out while a change was being saved
      const load = ++latestLoad
      set({ loading: true, error: null })
      try {
        const items = await resource.list(token)
        if (load === latestLoad) set({ items, loading: false })
      } catch (error) {
        if (load === latestLoad) set({ error: error.message, loading: false })
      }
    },

    get: (id) => resource.get(currentToken(), id),

    create: async (body) => {
      const item = await resource.create(currentToken(), body)
      await get().load()
      return item
    },

    update: async (id, body) => {
      const item = await resource.update(currentToken(), id, body)
      await get().load()
      return item
    },

    remove: async (id) => {
      await resource.remove(currentToken(), id)
      await get().load()
    },
  }))

  // Another token means another user: forget everything, also answers that are
  // still on their way.
  useAuthStore.subscribe((state, previous) => {
    if (state.token === previous.token) return
    latestLoad += 1
    useStore.setState(EMPTY)
  })

  return useStore
}
