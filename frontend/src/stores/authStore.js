import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import * as api from '../services/api'

export const AUTH_STORAGE_KEY = 'tennis-journal-auth'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user: null,

      login: async (credentials) => {
        const { access_token: token } = await api.login(credentials)
        set({ token, user: null })
      },

      // Creates the account, then logs in. If only the login fails, the error
      // has accountCreated: true, because registering again would give a 409.
      register: async (credentials) => {
        await api.register(credentials)
        try {
          await get().login(credentials)
        } catch (error) {
          error.accountCreated = true
          throw error
        }
      },

      loadUser: async () => {
        const user = await api.getMe(get().token)
        set({ user })
      },

      logout: () => set({ token: null, user: null }),
    }),
    { name: AUTH_STORAGE_KEY, partialize: ({ token }) => ({ token }) },
  ),
)

api.setUnauthorizedHandler(() => useAuthStore.getState().logout())
