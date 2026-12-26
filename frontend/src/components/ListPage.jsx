import { useEffect, useState } from 'react'
import ConfirmDelete from './ConfirmDelete'
import ItemForm from './ItemForm'
import LoadError from './LoadError'
import Surface from './Surface'

const NO_ROW = { id: null, mode: null }

// The page for opponents, courts and tags: an add form with the list below it.
export default function ListPage({ title, singular, useStore, withSurface = false, deleteNote = '' }) {
  const { items, loading, error, load, create, update, remove } = useStore()
  // Only one row at a time is being edited or deleted.
  const [open, setOpen] = useState(NO_ROW)
  // The button that opened the last row, so the keyboard focus can return to it.
  const [lastOpen, setLastOpen] = useState(NO_ROW)

  useEffect(() => {
    load()
  }, [load])

  function openRow(id, mode) {
    setOpen({ id, mode })
    setLastOpen({ id, mode })
  }

  const closeRow = () => setOpen(NO_ROW)

  function renderRow(item) {
    if (open.id === item.id && open.mode === 'edit') {
      return (
        <ItemForm
          label={`Edit ${item.name}`}
          item={item}
          withSurface={withSurface}
          submitLabel="Save"
          autoFocus
          onSave={async (body) => {
            await update(item.id, body)
            closeRow()
          }}
          onCancel={closeRow}
        />
      )
    }

    const openedBy = (mode) => lastOpen.id === item.id && lastOpen.mode === mode
    return (
      <>
        <div className="row-text">
          <span className="row-name">{item.name}</span>
          {withSurface && <Surface surface={item.surface} />}
        </div>
        {open.id === item.id ? (
          <ConfirmDelete
            question={`Delete ${item.name}?${deleteNote}`}
            onDelete={async () => {
              await remove(item.id)
              closeRow()
            }}
            onClose={closeRow}
          />
        ) : (
          <div className="actions">
            <button
              type="button"
              className="button button-quiet"
              aria-label={`Edit ${item.name}`}
              autoFocus={openedBy('edit')}
              onClick={() => openRow(item.id, 'edit')}
            >
              Edit
            </button>
            <button
              type="button"
              className="button button-quiet button-quiet-danger"
              aria-label={`Delete ${item.name}`}
              autoFocus={openedBy('delete')}
              onClick={() => openRow(item.id, 'delete')}
            >
              Delete
            </button>
          </div>
        )}
      </>
    )
  }

  return (
    <main className="page">
      <h1>{title}</h1>

      <section className="card">
        <ItemForm
          label={`Add ${singular}`}
          withSurface={withSurface}
          submitLabel={`Add ${singular}`}
          onSave={create}
        />
      </section>

      {error && <LoadError message={error} onRetry={load} />}
      {!items && !error && <p role="status">Loading…</p>}
      {items?.length === 0 && (
        <p className="empty">
          No {title.toLowerCase()} yet. Add your first {singular} above.
        </p>
      )}
      {items?.length > 0 && (
        <ul className="card rows" aria-label={title} aria-busy={loading}>
          {items.map((item) => (
            <li key={item.id} className="row">
              {renderRow(item)}
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
