import { useEffect, useRef, useState } from 'react'

// The state of one form: whether it is being saved and what the server refused.
// `fieldNames` are the fields the form can show an error under; a message for
// anything else ends up in `formError`. The first refused field gets the focus,
// because on a phone it can be far above the save button.
export function useSave(save, fieldNames) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const formRef = useRef(null)
  // `saving` disables the button only after a render; this also stops a second
  // tap that comes before it.
  const busyRef = useRef(false)

  useEffect(() => {
    if (!error) return
    const fields = [...formRef.current.elements]
    fields.find((field) => field.hasAttribute('aria-invalid'))?.focus()
  }, [error])

  const fieldErrors = error?.fields ?? {}
  const refusedFields = Object.keys(fieldErrors)
  const allShown = refusedFields.length > 0 && refusedFields.every((name) => fieldNames.includes(name))

  async function handleSubmit(event) {
    event.preventDefault()
    if (busyRef.current) return
    busyRef.current = true
    formRef.current = event.currentTarget
    setSaving(true)
    setError(null)
    try {
      await save()
    } catch (saveError) {
      setError(saveError)
    } finally {
      busyRef.current = false
      setSaving(false)
    }
  }

  return { saving, fieldErrors, formError: error && !allShown ? error.message : null, handleSubmit }
}
