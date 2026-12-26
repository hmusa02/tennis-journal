import { useState } from 'react'

// Asks before deleting. When the server refuses, it shows why instead.
export default function ConfirmDelete({ question, onDelete, onClose }) {
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState(null)

  async function handleDelete() {
    setDeleting(true)
    try {
      await onDelete()
    } catch (deleteError) {
      setError(deleteError.message)
    }
  }

  if (error) {
    return (
      <div className="confirm">
        <p role="alert" className="error">
          {error}
        </p>
        <button type="button" className="button button-secondary" autoFocus onClick={onClose}>
          Close
        </button>
      </div>
    )
  }

  return (
    <div className="confirm" role="group" aria-label={question}>
      <p>{question}</p>
      <div className="actions">
        <button type="button" className="button button-danger" disabled={deleting} onClick={handleDelete}>
          {deleting ? 'Deleting…' : 'Delete'}
        </button>
        <button
          type="button"
          className="button button-secondary"
          autoFocus
          disabled={deleting}
          onClick={onClose}
        >
          Cancel
        </button>
      </div>
    </div>
  )
}
