import { useState } from 'react'

// The state of one form: whether it is being saved and what the server refused.
// `fieldNames` are the fields the form can show an error under; a message for
// anything else ends up in `formError`.
export function useSave(save, fieldNames) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  const fieldErrors = error?.fields ?? {}
  const refusedFields = Object.keys(fieldErrors)
  const allShown = refusedFields.length > 0 && refusedFields.every((name) => fieldNames.includes(name))

  async function handleSubmit(event) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await save()
    } catch (saveError) {
      setError(saveError)
    } finally {
      setSaving(false)
    }
  }

  return { saving, fieldErrors, formError: error && !allShown ? error.message : null, handleSubmit }
}
