// The surface names are fixed by the backend.
export const SURFACES = { hard: 'Hard', clay: 'Clay', grass: 'Grass', carpet: 'Carpet' }

export default function Surface({ surface }) {
  return (
    <span className="surface">
      <span className={`surface-dot surface-${surface}`} aria-hidden="true" />
      {SURFACES[surface]}
    </span>
  )
}
