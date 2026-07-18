import { useEffect, useRef, useState } from 'react'
import { Play, Gauge, Target, ListOrdered, Timer, UploadCloud, RotateCcw, FileJson } from 'lucide-react'
import {
  runEvaluation,
  uploadEvalDataset,
  getEvalDatasetInfo,
  resetEvalDataset,
  getErrorMessage,
} from '../api/client'
import LoadingSpinner from './LoadingSpinner'
import ErrorBanner from './ErrorBanner'

// Single Responsibility: trigger a run of the evaluation suite, manage
// which dataset it runs against (default sample vs. a user-uploaded one),
// and display the results. All metric CALCULATION happens on the backend
// (evaluation/metrics.py) - this component only renders numbers it's given.
export default function EvaluationDashboard() {
  const [result, setResult] = useState(null)
  const [isRunning, setIsRunning] = useState(false)
  const [error, setError] = useState(null)

  const [datasetInfo, setDatasetInfo] = useState(null)
  const [isUploading, setIsUploading] = useState(false)
  const [datasetError, setDatasetError] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    refreshDatasetInfo()
  }, [])

  async function refreshDatasetInfo() {
    try {
      const info = await getEvalDatasetInfo()
      setDatasetInfo(info)
    } catch (err) {
      // Non-fatal - the "Run evaluation" button still works with whatever
      // dataset is active on the backend, we just won't show its status.
      console.error('Could not load eval dataset info:', getErrorMessage(err))
    }
  }

  async function handleDatasetFile(file) {
    if (!file) return
    setDatasetError(null)
    setIsUploading(true)
    try {
      await uploadEvalDataset(file)
      await refreshDatasetInfo()
      setResult(null) // old results were scored against the previous dataset
    } catch (err) {
      setDatasetError(getErrorMessage(err))
    } finally {
      setIsUploading(false)
    }
  }

  async function handleResetDataset() {
    setDatasetError(null)
    try {
      await resetEvalDataset()
      await refreshDatasetInfo()
      setResult(null)
    } catch (err) {
      setDatasetError(getErrorMessage(err))
    }
  }

  async function handleRun() {
    setIsRunning(true)
    setError(null)
    try {
      const data = await runEvaluation()
      setResult(data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setIsRunning(false)
    }
  }

  return (
    <div className="h-full overflow-y-auto px-8 py-8 max-w-4xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-ink">Retrieval Evaluation</h1>
        <p className="text-sm text-muted mt-1 max-w-lg">
          Runs a set of test questions through retrieval and scores how well it performed.
        </p>
      </div>

      <DatasetPanel
        datasetInfo={datasetInfo}
        isUploading={isUploading}
        error={datasetError}
        onDismissError={() => setDatasetError(null)}
        onUpload={() => inputRef.current?.click()}
        onReset={handleResetDataset}
      />
      <input
        ref={inputRef}
        type="file"
        accept=".json"
        className="hidden"
        onChange={(e) => handleDatasetFile(e.target.files?.[0])}
      />

      <button
        onClick={handleRun}
        disabled={isRunning}
        className="flex items-center gap-2 bg-ink text-white text-sm font-medium px-4 py-2.5 rounded-xl hover:bg-ink/90 disabled:opacity-40"
      >
        <Play className="w-4 h-4" />
        {isRunning ? 'Running...' : 'Run evaluation'}
      </button>

      {isRunning && <LoadingSpinner label="Running evaluation queries against the vector store..." />}
      <ErrorBanner message={error} onDismiss={() => setError(null)} />

      {result && !isRunning && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <MetricCard icon={Target} label="Hit Rate" value={result.hit_rate} format="percent" />
            <MetricCard icon={ListOrdered} label="Recall@K" value={result.recall_at_k} format="percent" />
            <MetricCard icon={Gauge} label="MRR" value={result.mrr} format="decimal" />
            <MetricCard icon={Timer} label="Avg Latency" value={result.avg_latency_ms} format="ms" />
          </div>

          <div className="border border-line rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-paper text-muted text-xs uppercase tracking-wide">
                <tr>
                  <th className="text-left px-4 py-2.5 font-medium">Question</th>
                  <th className="text-left px-4 py-2.5 font-medium">Hit</th>
                  <th className="text-left px-4 py-2.5 font-medium">Recall</th>
                  <th className="text-left px-4 py-2.5 font-medium">Reciprocal Rank</th>
                  <th className="text-left px-4 py-2.5 font-medium">Latency</th>
                </tr>
              </thead>
              <tbody>
                {result.results.map((row, index) => (
                  <tr key={index} className="border-t border-line">
                    <td className="px-4 py-2.5 text-ink">{row.question}</td>
                    <td className="px-4 py-2.5">
                      <HitBadge hit={row.hit} />
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs text-ink">{row.recall.toFixed(2)}</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-ink">{row.reciprocal_rank.toFixed(2)}</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-muted">{row.latency_ms}ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}

function DatasetPanel({ datasetInfo, isUploading, error, onDismissError, onUpload, onReset }) {
  return (
    <div className="border border-line rounded-xl bg-panel p-4 space-y-3">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div className="flex items-center gap-2 text-sm text-ink">
          <FileJson className="w-4 h-4 text-grounded-500 shrink-0" />
          {datasetInfo ? (
            <span>
              Using {datasetInfo.is_custom ? 'your uploaded' : 'the default sample'} dataset -{' '}
              <strong>{datasetInfo.num_queries}</strong> question{datasetInfo.num_queries === 1 ? '' : 's'}
            </span>
          ) : (
            <span className="text-muted">Loading dataset info...</span>
          )}
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {datasetInfo?.is_custom && (
            <button
              onClick={onReset}
              className="flex items-center gap-1.5 text-xs text-muted hover:text-ink border border-line rounded-lg px-3 py-1.5"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset to sample
            </button>
          )}
          <button
            onClick={onUpload}
            disabled={isUploading}
            className="flex items-center gap-1.5 text-xs font-medium text-grounded-600 border border-grounded-100 bg-grounded-50 rounded-lg px-3 py-1.5 hover:bg-grounded-100 disabled:opacity-40"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            {isUploading ? 'Uploading...' : 'Upload test dataset (.json)'}
          </button>
        </div>
      </div>

      <p className="text-xs text-muted">
        Expected format:{' '}
        <code className="font-mono bg-paper border border-line rounded px-1 py-0.5">
          {'{ "queries": [{ "question": "...", "expected_keyword": "..." }] }'}
        </code>
      </p>

      <ErrorBanner message={error} onDismiss={onDismissError} />
    </div>
  )
}

function MetricCard({ icon: Icon, label, value, format }) {
  let displayValue = value
  if (format === 'percent') displayValue = `${(value * 100).toFixed(0)}%`
  if (format === 'decimal') displayValue = value.toFixed(2)
  if (format === 'ms') displayValue = `${value}ms`

  return (
    <div className="border border-line rounded-xl p-4 bg-panel">
      <div className="flex items-center gap-1.5 text-muted text-xs mb-2">
        <Icon className="w-3.5 h-3.5" />
        {label}
      </div>
      <p className="text-2xl font-semibold text-ink font-mono">{displayValue}</p>
    </div>
  )
}

function HitBadge({ hit }) {
  const isHit = hit === 1
  return (
    <span
      className={`text-xs font-medium px-2 py-0.5 rounded-full ${
        isHit ? 'bg-grounded-50 text-grounded-600' : 'bg-red-50 text-red-600'
      }`}
    >
      {isHit ? 'Hit' : 'Miss'}
    </span>
  )
}
