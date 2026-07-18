import { X, FileText, Image as ImageIcon, File } from 'lucide-react'

// Single Responsibility: display the retrieved chunks (sources) behind a
// specific answer, as a slide-over panel. This is what lets the user
// verify an answer is actually grounded in their documents, instead of
// just trusting the LLM.
export default function SourceViewer({ sources, onClose }) {
  if (!sources) return null

  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-ink/30" onClick={onClose} />

      {/* Panel */}
      <div className="relative w-full max-w-md h-full bg-panel border-l border-line shadow-xl overflow-y-auto">
        <div className="sticky top-0 bg-panel border-b border-line px-5 py-4 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-ink">Sources</h2>
            <p className="text-xs text-muted mt-0.5">
              {sources.length} chunk{sources.length === 1 ? '' : 's'} used to ground this answer
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label="Close source viewer"
            className="text-muted hover:text-ink"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          {sources.map((source, index) => (
            <SourceCard key={index} index={index + 1} source={source} />
          ))}
        </div>
      </div>
    </div>
  )
}

function SourceCard({ index, source }) {
  const { content, metadata, score } = source
  const fileType = metadata?.file_type

  return (
    <div className="border border-line rounded-xl overflow-hidden">
      <div className="flex items-center justify-between bg-paper px-4 py-2.5 border-b border-line">
        <div className="flex items-center gap-2 min-w-0">
          <FileTypeIcon fileType={fileType} />
          <div className="min-w-0">
            <p className="text-sm font-medium text-ink truncate">
              [{index}] {metadata?.source || 'Unknown source'}
            </p>
            {metadata?.page && <p className="text-xs text-muted">Page {metadata.page}</p>}
          </div>
        </div>
        <span className="shrink-0 font-mono text-xs bg-grounded-50 text-grounded-600 px-2 py-1 rounded-md">
          {(score * 100).toFixed(1)}%
        </span>
      </div>
      <p className="text-sm text-ink/80 px-4 py-3 leading-relaxed whitespace-pre-wrap">{content}</p>
    </div>
  )
}

function FileTypeIcon({ fileType }) {
  if (fileType === 'image') return <ImageIcon className="w-4 h-4 text-signal-500 shrink-0" />
  if (fileType === 'pdf') return <FileText className="w-4 h-4 text-grounded-500 shrink-0" />
  return <File className="w-4 h-4 text-muted shrink-0" />
}
