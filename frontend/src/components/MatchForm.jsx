import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { formatDate, today } from '../dates'
import { useCourtStore } from '../stores/courtStore'
import { useMatchStore } from '../stores/matchStore'
import { useOpponentStore } from '../stores/opponentStore'
import { useTagStore } from '../stores/tagStore'
import { useSave } from '../useSave'
import ConfirmDelete from './ConfirmDelete'
import Field from './Field'
import QuickAdd from './QuickAdd'
import { SURFACES } from './Surface'

const FORM_ID = 'match-form'
const FIELD_NAMES = ['opponent_id', 'court_id', 'match_date', 'score', 'tag_ids', 'notes']

function initialValues(match) {
  return {
    opponentId: String(match?.opponent.id ?? ''),
    courtId: String(match?.court.id ?? ''),
    matchDate: match?.match_date ?? today(),
    score: match?.score ?? '',
    tagIds: match?.tags.map((tag) => tag.id) ?? [],
    notes: match?.notes ?? '',
  }
}

// PUT clears whatever is missing, so the body always has every field.
function requestBody(values) {
  return {
    opponent_id: Number(values.opponentId),
    court_id: Number(values.courtId),
    match_date: values.matchDate,
    score: values.score || null,
    tag_ids: values.tagIds,
    notes: values.notes || null,
  }
}

// Adds a match, or edits the given one. The opponents, courts and tags are
// already loaded (see MatchFormPage).
//
// The "+ New" forms cannot be inside the match <form>, because HTML does not
// allow nested forms. So the fields belong to it through their `form`
// attribute, and Enter in a "+ New" form never saves the match.
export default function MatchForm({ match }) {
  const navigate = useNavigate()
  const { items: opponents, create: createOpponent } = useOpponentStore()
  const { items: courts, create: createCourt } = useCourtStore()
  const { items: tags, create: createTag } = useTagStore()
  const { create, update, remove } = useMatchStore()
  const [values, setValues] = useState(() => initialValues(match))
  const [confirming, setConfirming] = useState(false)
  const { saving, fieldErrors, formError, handleSubmit } = useSave(async () => {
    const body = requestBody(values)
    await (match ? update(match.id, body) : create(body))
    navigate('/')
  }, FIELD_NAMES)

  const setValue = (name, value) => setValues((current) => ({ ...current, [name]: value }))

  // The props that connect a field to its value, its error and the form.
  const bind = (name, apiName) => ({
    form: FORM_ID,
    value: values[name],
    error: fieldErrors[apiName],
    onChange: (event) => setValue(name, event.target.value),
  })

  function toggleTag(id) {
    const { tagIds } = values
    setValue('tagIds', tagIds.includes(id) ? tagIds.filter((tagId) => tagId !== id) : [...tagIds, id])
  }

  return (
    <div className="card form">
      <form id={FORM_ID} aria-label="Match" onSubmit={handleSubmit} />

      <div className="pick">
        <Field label="Opponent" as="select" required {...bind('opponentId', 'opponent_id')}>
          <option value="">Choose an opponent</option>
          {opponents.map((opponent) => (
            <option key={opponent.id} value={opponent.id}>
              {opponent.name}
            </option>
          ))}
        </Field>
        <QuickAdd
          singular="opponent"
          startOpen={opponents.length === 0}
          onSave={async (body) => setValue('opponentId', String((await createOpponent(body)).id))}
        />
      </div>

      <div className="pick">
        <Field label="Court" as="select" required {...bind('courtId', 'court_id')}>
          <option value="">Choose a court</option>
          {courts.map((court) => (
            <option key={court.id} value={court.id}>
              {court.name} ({SURFACES[court.surface]})
            </option>
          ))}
        </Field>
        <QuickAdd
          singular="court"
          withSurface
          startOpen={courts.length === 0}
          onSave={async (body) => setValue('courtId', String((await createCourt(body)).id))}
        />
      </div>

      <div className="match-fields">
        <Field label="Date" type="date" required {...bind('matchDate', 'match_date')} />
        <Field
          label="Score"
          hint="For example 6-4 3-6 7-6(5). Leave empty for a planned match."
          autoComplete="off"
          {...bind('score', 'score')}
        />
      </div>

      <fieldset className="tag-picker">
        <legend>Tags</legend>
        {tags.map((tag) => (
          <label key={tag.id} className="tag-option">
            <input
              type="checkbox"
              checked={values.tagIds.includes(tag.id)}
              onChange={() => toggleTag(tag.id)}
            />
            {tag.name}
          </label>
        ))}
        <QuickAdd
          singular="tag"
          onSave={async (body) => {
            const tag = await createTag(body)
            setValues((current) => ({ ...current, tagIds: [...current.tagIds, tag.id] }))
          }}
        />
        {fieldErrors.tag_ids && (
          <p role="alert" className="error">
            {fieldErrors.tag_ids}
          </p>
        )}
      </fieldset>

      <Field label="Notes" as="textarea" rows={5} {...bind('notes', 'notes')} />

      {formError && (
        <p role="alert" className="error">
          {formError}
        </p>
      )}

      <div className="actions">
        <button type="submit" form={FORM_ID} className="button" disabled={saving}>
          {saving ? 'Saving…' : 'Save match'}
        </button>
        <Link to="/" className="button button-secondary">
          Cancel
        </Link>
      </div>

      {match && (
        <div className="danger-zone">
          {confirming ? (
            <ConfirmDelete
              question={`Delete the match against ${match.opponent.name} on ${formatDate(match.match_date)}?`}
              onDelete={async () => {
                await remove(match.id)
                navigate('/')
              }}
              onClose={() => setConfirming(false)}
            />
          ) : (
            <button
              type="button"
              className="button button-quiet button-quiet-danger"
              onClick={() => setConfirming(true)}
            >
              Delete match
            </button>
          )}
        </div>
      )}
    </div>
  )
}
