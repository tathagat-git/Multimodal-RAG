import { MessageSquarePlus, MessageSquareText, Trash2 } from 'lucide-react'

// Single Responsibility: list past chat sessions and let the user switch
// between them or start a new one. It does NOT know how messages are sent
// or how the RAG pipeline works - it only stores/restores session state
// that App.jsx hands it.
export default function ChatHistorySidebar({ sessions, activeSessionId, onSelect, onNewChat, onDelete }) {
  return (
    <div className="flex flex-col h-full">
      <button
        onClick={onNewChat}
        className="flex items-center gap-2 mx-3 mt-3 mb-2 px-3 py-2 rounded-xl bg-white/5 hover:bg-white/10 text-white text-sm font-medium transition-colors"
      >
        <MessageSquarePlus className="w-4 h-4" />
        New chat
      </button>

      <div className="flex-1 overflow-y-auto px-2 space-y-0.5">
        {sessions.length === 0 && (
          <p className="text-xs text-white/40 px-3 py-2">Your chats will appear here.</p>
        )}

        {sessions.map((session) => (
          <div
            key={session.id}
            onClick={() => onSelect(session.id)}
            role="button"
            tabIndex={0}
            className={`group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer text-sm transition-colors
              ${session.id === activeSessionId ? 'bg-white/10 text-white' : 'text-white/70 hover:bg-white/5'}`}
          >
            <MessageSquareText className="w-3.5 h-3.5 shrink-0" />
            <span className="flex-1 truncate">{session.title}</span>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onDelete(session.id)
              }}
              aria-label="Delete chat"
              className="opacity-0 group-hover:opacity-100 text-white/40 hover:text-red-400 shrink-0"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
