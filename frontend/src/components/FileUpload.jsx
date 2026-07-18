import { useRef, useState } from 'react'
import { FileText, UploadCloud, CheckCircle2 } from 'lucide-react'
import { uploadFile, getErrorMessage } from '../api/client'
import LoadingSpinner from './LoadingSpinner'
import ErrorBanner from './ErrorBanner'

const ACCEPTED_EXTENSIONS = '.pdf,.docx,.txt,.png,.jpg,.jpeg'

// Single Responsibility: let the user pick or drag a file, send it to the
// backend, and show upload progress/result. It does NOT know anything
// about chunking, embeddings, or FAISS - that's the backend's job.
export default function FileUpload({ onUploaded }) {
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState(null)
  const [lastUploaded, setLastUploaded] = useState(null)
  const inputRef = useRef(null)

  async function handleFile(file) {
    if (!file) return
    setError(null)
    setIsUploading(true)
    setLastUploaded(null)

    try {
      const result = await uploadFile(file)
      setLastUploaded(result)
      onUploaded?.(result)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setIsUploading(false)
    }
  }

  function onDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    handleFile(file)
  }

  return (
    <div className="space-y-2">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        className={`flex items-center gap-3 border border-dashed rounded-xl px-4 py-3 cursor-pointer transition-colors
          ${isDragging ? 'border-grounded-500 bg-grounded-50' : 'border-line bg-panel hover:border-grounded-400'}`}
      >
        <UploadCloud className="w-5 h-5 text-grounded-500 shrink-0" />
        <div className="text-sm">
          <p className="font-medium text-ink">Drop a file here, or click to browse</p>
          <p className="text-muted text-xs mt-0.5">PDF, DOCX, TXT, PNG, JPG, JPEG</p>
        </div>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_EXTENSIONS}
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      {isUploading && <LoadingSpinner label="Indexing document..." />}

      {lastUploaded && !isUploading && (
        <div className="flex items-center gap-2 text-xs text-grounded-600 bg-grounded-50 border border-grounded-100 rounded-lg px-3 py-2">
          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
          <FileText className="w-3.5 h-3.5 shrink-0" />
          <span>
            <strong>{lastUploaded.filename}</strong> indexed into {lastUploaded.num_chunks} chunk
            {lastUploaded.num_chunks === 1 ? '' : 's'}
          </span>
        </div>
      )}

      <ErrorBanner message={error} onDismiss={() => setError(null)} />
    </div>
  )
}
