import { useEffect, useRef, useState } from 'react'
import { Send } from 'lucide-react'
import { askQuestion, getErrorMessage } from '../api/client'
import MessageBubble from './MessageBubble'
import LoadingSpinner from './LoadingSpinner'
import ErrorBanner from './ErrorBanner'

// Single Responsibility: own the message list for the CURRENT chat session,
// send new questions to the backend, and render the conversation. It does
// not know about chat HISTORY across sessions - that's ChatHistorySidebar's
// job, which just persists/restores whatever messages this component holds.
export default function ChatWindow({ messages, setMessages, onViewSources }) {
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [error, setError] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isSending])

  async function handleSend() {
    const question = input.trim()
    if (!question || isSending) return

    setError(null)
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: question }])
    setIsSending(true)

    try {
      const result = await askQuestion(question)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: result.answer,
          sources: result.sources,
          latencyMs: result.latency_ms,
        },
      ])
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setIsSending(false)
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-5">
        {messages.length === 0 && (
          <div className="h-full flex items-center justify-center text-center">
            <div className="max-w-sm">
              <p className="text-ink font-medium">Ask something about your documents</p>
              <p className="text-muted text-sm mt-1">
                Upload a PDF, DOCX, TXT or image above, then ask a question grounded in its content.
              </p>
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <MessageBubble key={index} message={message} onViewSources={onViewSources} />
        ))}

        {isSending && (
          <div className="pl-11">
            <LoadingSpinner label="Retrieving context and generating an answer..." />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <div className="border-t border-line px-6 py-4 space-y-2">
        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <div className="flex items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
            placeholder="Ask a question about your uploaded documents..."
            className="flex-1 resize-none rounded-xl border border-line bg-panel px-4 py-2.5 text-sm text-ink placeholder:text-muted focus:border-grounded-400"
          />
          <button
            onClick={handleSend}
            disabled={isSending || !input.trim()}
            className="shrink-0 flex items-center justify-center w-10 h-10 rounded-xl bg-grounded-500 text-white disabled:opacity-40 hover:bg-grounded-600 transition-colors"
            aria-label="Send question"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
