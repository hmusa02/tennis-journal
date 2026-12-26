// Dates are 'YYYY-MM-DD' strings without a time.

// Today in the player's timezone. toISOString() would give the UTC day, which
// is wrong around midnight.
export function today() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

// Read and written in UTC, so the day never shifts with the timezone.
const DISPLAY = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})

export function formatDate(date) {
  return DISPLAY.format(new Date(`${date}T00:00Z`))
}
