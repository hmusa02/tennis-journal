// Small inline icons. They are decoration: the text next to them has the meaning.
function Icon({ children }) {
  return (
    <svg
      className="icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

export function BallIcon() {
  return (
    <svg className="ball" viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="11" className="ball-felt" />
      <path d="M4.5 4 Q11 12 4.5 20 M19.5 4 Q13 12 19.5 20" className="ball-seam" />
    </svg>
  )
}

export function RacketIcon() {
  return (
    <Icon>
      <ellipse cx="14.5" cy="9" rx="6" ry="6.5" transform="rotate(40 14.5 9)" />
      <path d="M10 14 L3.5 20.5 M11 5.5 L18 12.5 M17.5 5 L10.5 12" />
    </Icon>
  )
}

export function PlayerIcon() {
  return (
    <Icon>
      <circle cx="12" cy="7.5" r="4" />
      <path d="M4 20.5 C4 16 7.5 14 12 14 S20 16 20 20.5" />
    </Icon>
  )
}

export function CourtIcon() {
  return (
    <Icon>
      <rect x="3" y="4" width="18" height="16" rx="1" />
      <path d="M12 4 V20 M3 8 H21 M3 16 H21 M7 12 H17" />
    </Icon>
  )
}

export function TagIcon() {
  return (
    <Icon>
      <path d="M3.5 3.5 H12 L20.5 12 L12 20.5 L3.5 12 Z" />
      <circle cx="8" cy="8" r="0.75" />
    </Icon>
  )
}

export function AskIcon() {
  return (
    <Icon>
      <path d="M4 4 H20 V16.5 H11 L6.5 20.5 V16.5 H4 Z" />
      <path d="M8 8.5 H16 M8 12 H13" />
    </Icon>
  )
}
