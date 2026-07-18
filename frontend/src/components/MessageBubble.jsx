import { BookOpenText, Bot, User, Clock } from 'lucide-react'

// Single Responsibility: render one chat message (either from the user or
// the assistant). For assistant messages, it also shows a small "View
// sources" button that opens the SourceViewer panel via a callback.
export default function MessageBubble({ message, onViewSources }) {
  const isUser = message.role === 'user'

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 mt-0.5
          ${isUser ? 'bg-ink text-white' : 'bg-grounded-500 text-white'}`}
      >
        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
      </div>

      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1.5`}>
        <div
          className={`rounded-xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap
            ${isUser ? 'bg-ink text-white' : 'bg-panel border border-line text-ink'}`}
        >
          {message.content}
        </div>

        {!isUser && message.sources?.length > 0 && (
          <div className="flex items-center gap-3 px-1">
            <button
              onClick={() => onViewSources(message.sources)}
              className="flex items-center gap-1.5 text-xs text-grounded-600 hover:text-grounded-500 font-medium"
            >
              <BookOpenText className="w-3.5 h-3.5" />
              View {message.sources.length} source{message.sources.length === 1 ? '' : 's'}
            </button>
            {message.latencyMs != null && (
              <span className="flex items-center gap-1 text-xs text-muted">
                <Clock className="w-3.5 h-3.5" />
                {message.latencyMs}ms
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
