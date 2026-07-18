import axios from 'axios'

// Single Responsibility: this file is the ONLY place that knows the backend's
// base URL and endpoint paths. Every component imports these functions
// instead of calling axios directly, so if an endpoint path ever changes,
// there is exactly one place to update it.

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  timeout: 60000, // generous timeout - LLM calls and embedding a big PDF can take a while
})

/**
 * Upload a single file to the backend for indexing.
 * Input: File object from an <input type="file"> or drag-and-drop event.
 * Output: { filename, file_type, num_chunks, status }
 */
export async function uploadFile(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * Ask a question against the currently indexed documents.
 * Input: question string, optional topK override.
 * Output: { answer, sources: [{content, metadata, score}], latency_ms }
 */
export async function askQuestion(question, topK) {
  const response = await api.post('/chat', {
    question,
    top_k: topK ?? null,
  })
  return response.data
}

/**
 * Run the evaluation suite (Hit Rate, Recall@K, MRR, Latency).
 * Output: { hit_rate, recall_at_k, mrr, avg_latency_ms, num_queries, results }
 */
export async function runEvaluation() {
  const response = await api.get('/evaluate')
  return response.data
}

/**
 * Upload a custom evaluation dataset (.json file) so you can test retrieval
 * quality against your own documents instead of the generic sample.
 * Expected file shape: { "queries": [{ "question": "...", "expected_keyword": "..." }] }
 * Output: { num_queries, status }
 */
export async function uploadEvalDataset(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/evaluate/dataset', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * Check which evaluation dataset is currently active.
 * Output: { is_custom, num_queries }
 */
export async function getEvalDatasetInfo() {
  const response = await api.get('/evaluate/dataset')
  return response.data
}

/**
 * Discard the uploaded dataset and fall back to the shipped sample.
 * Output: { is_custom, num_queries }
 */
export async function resetEvalDataset() {
  const response = await api.delete('/evaluate/dataset')
  return response.data
}

/**
 * Check whether the backend is reachable and whether documents are indexed.
 * Output: { status, vector_store_ready }
 */
export async function checkHealth() {
  const response = await api.get('/health')
  return response.data
}

/**
 * Pull a readable error message out of an axios error, whatever shape it's in.
 * Every component uses this so error messages look consistent across the app.
 */
export function getErrorMessage(error) {
  if (error.response?.data?.detail) {
    return error.response.data.detail
  }
  if (error.code === 'ECONNABORTED') {
    return 'The request took too long and timed out. Please try again.'
  }
  if (error.message === 'Network Error') {
    return 'Could not reach the backend. Is it running on ' + API_BASE_URL + '?'
  }
  return error.message || 'Something went wrong.'
}
