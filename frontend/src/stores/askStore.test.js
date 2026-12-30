import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../services/api'
import { useAskStore } from './askStore'
import { useAuthStore } from './authStore'

const MATCH = { id: 7 }
const ANSWER = { answer: 'You slide late.', sources: [MATCH] }
const EMPTY = { question: '', answer: null, sources: [], loading: false, error: null }

const store = () => useAskStore.getState()

function askQuestion(question = 'What about clay?') {
  store().setQuestion(question)
  return store().ask()
}

// An answer that arrives when the test says so.
function lateAnswer() {
  let arrive
  vi.spyOn(api, 'ask').mockReturnValueOnce(
    new Promise((resolve) => {
      arrive = () => resolve(ANSWER)
    }),
  )
  return () => arrive()
}

beforeEach(() => {
  useAuthStore.setState({ token: null })
  useAuthStore.setState({ token: 'abc' })
})

describe('askStore', () => {
  it('shows loading, then the answer, and keeps the question', async () => {
    const ask = vi.spyOn(api, 'ask').mockResolvedValue(ANSWER)

    const asking = askQuestion()
    expect(store()).toMatchObject({ loading: true, answer: null })
    await asking

    expect(ask).toHaveBeenCalledExactlyOnceWith('abc', 'What about clay?')
    expect(store()).toMatchObject({ ...ANSWER, question: 'What about clay?', loading: false, error: null })
  })

  it('an error replaces the old answer, and the next answer clears the error', async () => {
    const failure = new Error('Try again tomorrow.')
    vi.spyOn(api, 'ask').mockResolvedValue(ANSWER).mockResolvedValueOnce(ANSWER).mockRejectedValueOnce(failure)
    await askQuestion()

    await askQuestion()
    expect(store()).toMatchObject({ ...EMPTY, question: 'What about clay?', error: failure })

    await askQuestion()
    expect(store()).toMatchObject({ ...ANSWER, error: null })
  })

  it('does not send a blank question', async () => {
    const ask = vi.spyOn(api, 'ask').mockResolvedValue(ANSWER)

    await askQuestion('  \n ')

    expect(ask).not.toHaveBeenCalled()
  })

  it('does not send a second question while one is loading', async () => {
    const arrive = lateAnswer()
    const asking = askQuestion()

    await store().ask()
    arrive()
    await asking

    expect(api.ask).toHaveBeenCalledOnce()
    expect(store().answer).toBe(ANSWER.answer)
  })

  it.each([
    ['logout', () => useAuthStore.getState().logout()],
    ['another token', () => useAuthStore.setState({ token: 'xyz' })],
  ])('%s forgets the question and the answer', async (_name, change) => {
    vi.spyOn(api, 'ask').mockResolvedValue(ANSWER)
    await askQuestion()

    change()

    expect(store()).toMatchObject(EMPTY)
  })

  it('an answer that arrives after a logout is ignored', async () => {
    const arrive = lateAnswer()
    const asking = askQuestion()

    useAuthStore.getState().logout()
    arrive()
    await asking

    expect(store()).toMatchObject(EMPTY)
  })
})
