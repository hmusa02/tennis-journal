import { useState } from 'react'
import ItemForm from './ItemForm'

// The "+ New" button in the match form. It opens a small form that adds a
// missing opponent, court or tag without leaving the match.
export default function QuickAdd({ singular, withSurface, startOpen = false, onSave }) {
  const [open, setOpen] = useState(startOpen)
  // Moves the focus only after the player used the button, not on page load.
  const [used, setUsed] = useState(false)

  function toggle(nextOpen) {
    setOpen(nextOpen)
    setUsed(true)
  }

  if (!open) {
    return (
      <button
        type="button"
        className="button button-secondary quick-add-button"
        aria-label={`New ${singular}`}
        autoFocus={used}
        onClick={() => toggle(true)}
      >
        + New
      </button>
    )
  }

  return (
    <div className="quick-add">
      <ItemForm
        label={`New ${singular}`}
        nameLabel={`New ${singular} name`}
        withSurface={withSurface}
        submitLabel={`Add ${singular}`}
        autoFocus={used}
        onSave={async (body) => {
          await onSave(body)
          toggle(false)
        }}
        onCancel={() => toggle(false)}
      />
    </div>
  )
}
