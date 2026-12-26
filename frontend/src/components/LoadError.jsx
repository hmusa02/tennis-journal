export default function LoadError({ message, onRetry }) {
  return (
    <div className="load-error">
      <p role="alert" className="error">
        {message}
      </p>
      <button type="button" className="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
