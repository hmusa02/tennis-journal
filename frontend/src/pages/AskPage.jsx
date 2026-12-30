import Field from '../components/Field'
import MatchCard from '../components/MatchCard'
import { useAskStore } from '../stores/askStore'

const MAX_QUESTION_LENGTH = 500

// Claude is told to write plain text. This hides the bold marks if it does not.
const withoutBoldMarks = (text) => text.replaceAll('**', '')

export default function AskPage() {
  const { question, answer, sources, loading, error, setQuestion, ask } = useAskStore()
  const questionError = error?.fields?.question

  function handleSubmit(event) {
    event.preventDefault()
    ask()
  }

  return (
    <main className="page">
      <h1>Ask your journal</h1>

      <form className="form card" aria-label="Ask a question" onSubmit={handleSubmit}>
        <Field
          label="Your question"
          as="textarea"
          rows={3}
          maxLength={MAX_QUESTION_LENGTH}
          hint="For example: What do I struggle with on clay?"
          value={question}
          error={questionError}
          onChange={(event) => setQuestion(event.target.value)}
        />
        {error && !questionError && (
          <p role="alert" className="error">
            {error.message}
          </p>
        )}
        <div className="actions">
          <button type="submit" className="button" disabled={loading || !question.trim()}>
            Ask
          </button>
        </div>
        <p className="hint">
          Your question and the matches found for it are sent to Claude, an AI service by Anthropic.
        </p>
      </form>

      {loading && <p role="status">Looking through your matches…</p>}
      {answer && (
        <section className="card" aria-label="Answer">
          <p role="status" className="answer">
            {withoutBoldMarks(answer)}
          </p>
        </section>
      )}
      {sources.length > 0 && (
        <>
          <h2>Matches used</h2>
          <ul className="match-list" aria-label="Matches used">
            {sources.map((match) => (
              <li key={match.id}>
                <MatchCard match={match} />
              </li>
            ))}
          </ul>
        </>
      )}
    </main>
  )
}
