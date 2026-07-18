import { AlertTriangle, X } from 'lucide-react'

// Single Responsibility: display an error message consistently, with an
// optional dismiss button. Used for upload errors, chat errors, and
// evaluation errors alike.
export default function ErrorBanner({ message, onDismiss }) {
  if (!message) return null

  return (
    <div className="flex items-start gap-2 bg-red-50 border border-red-200 text-red-800 rounded-xl px-4 py-3 text-sm">
      <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
      <p className="flex-1">{message}</p>
      {onDismiss && (
        <button
          onClick={onDismiss}
          aria-label="Dismiss error"
          className="shrink-0 text-red-500 hover:text-red-700"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  )
}
