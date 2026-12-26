import { useState } from 'react'
import { useSave } from '../useSave'
import Field from './Field'
import { SURFACES } from './Surface'

// Adds or edits an opponent, a court (withSurface) or a tag. `onSave` gets the
// request body and throws when the server refuses it.
export default function ItemForm({
  label,
  nameLabel = 'Name',
  item,
  withSurface,
  submitLabel,
  autoFocus,
  onSave,
  onCancel,
}) {
  const [name, setName] = useState(item?.name ?? '')
  const [surface, setSurface] = useState(item?.surface ?? '')
  const { saving, fieldErrors, formError, handleSubmit } = useSave(
    async () => {
      await onSave(withSurface ? { name, surface } : { name })
      setName('')
      setSurface('')
    },
    ['name', 'surface'],
  )

  return (
    <form className="form" aria-label={label} onSubmit={handleSubmit}>
      <div className="item-fields">
        <Field
          label={nameLabel}
          autoComplete="off"
          autoFocus={autoFocus}
          required
          value={name}
          error={fieldErrors.name}
          onChange={(event) => setName(event.target.value)}
        />
        {withSurface && (
          <Field
            label="Surface"
            as="select"
            required
            value={surface}
            error={fieldErrors.surface}
            onChange={(event) => setSurface(event.target.value)}
          >
            <option value="">Choose a surface</option>
            {Object.entries(SURFACES).map(([value, text]) => (
              <option key={value} value={value}>
                {text}
              </option>
            ))}
          </Field>
        )}
      </div>
      {formError && (
        <p role="alert" className="error">
          {formError}
        </p>
      )}
      <div className="actions">
        <button type="submit" className="button" disabled={saving}>
          {saving ? 'Saving…' : submitLabel}
        </button>
        {onCancel && (
          <button type="button" className="button button-secondary" disabled={saving} onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}
