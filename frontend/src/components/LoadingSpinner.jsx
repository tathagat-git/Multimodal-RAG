import { Loader2 } from 'lucide-react'

// Single Responsibility: one consistent loading indicator used everywhere
// in the app, so spinners don't look different depending on which
// component needed one.
export default function LoadingSpinner({ label }) {
  return (
    <div className="flex items-center gap-2 text-muted text-sm">
      <Loader2 className="w-4 h-4 animate-spin text-grounded-500" />
      {label && <span>{label}</span>}
    </div>
  )
}
