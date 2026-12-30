import { create } from 'zustand'
import * as api from '../services/api'
import { useAuthStore } from './authStore'

const NO_ANSWER = { answer: null, sources: [], loading: false, error: null }
const EMPTY = { question: '', ...NO_ANSWER }

// Only the newest question may write its answer.
let latestAsk = 0

// The last question and its answer. They stay here, so they are still on the
// page after opening one of the sources and going back.
export const useAskStore = create((set, get) => ({
  ...EMPTY,

  setQuestion: (question) => set({ question }),

  ask: async () => {
    const { question, loading } = get()
    if (loading || !question.trim()) return
    const thisAsk = ++latestAsk
    set({ ...NO_ANSWER, loading: true })
    try {
      const { answer, sources } = await api.ask(useAuthStore.getState().token, question)
      if (thisAsk === latestAsk) set({ answer, sources, loading: false })
    } catch (error) {
      if (thisAsk === latestAsk) set({ error, loading: false })
    }
  },
}))

// Another token means another user: forget everything, also an answer that is
// still on its way.
useAuthStore.subscribe((state, previous) => {
  if (state.token === previous.token) return
  latestAsk += 1
  useAskStore.setState(EMPTY)
})
