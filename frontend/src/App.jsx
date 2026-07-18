import { useEffect, useState } from 'react'
import { MessagesSquare, LineChart } from 'lucide-react'
import ChatHistorySidebar from './components/ChatHistorySidebar'
import ChatWindow from './components/ChatWindow'
import EvaluationDashboard from './components/EvaluationDashboard'
import FileUpload from './components/FileUpload'
import SourceViewer from './components/SourceViewer'

const STORAGE_KEY = 'rag-chat-sessions'

// Single Responsibility: own top-level app state (which tab is active,
// which chat session is active, the list of sessions) and lay out the
// sidebar + main content area. Each piece of actual functionality
// (uploading, chatting, evaluating) lives in its own component.
export default function App() {
  const [activeTab, setActiveTab] = useState('chat') // 'chat' | 'evaluation'
  const [sessions, setSessions] = useState(() => loadSessionsFromStorage())
  const [activeSessionId, setActiveSessionId] = useState(() => sessions[0]?.id ?? null)
  const [viewingSources, setViewingSources] = useState(null)

  // Persist sessions to localStorage whenever they change, so chat history
  // survives a page refresh. This is a real standalone app (not an
  // in-chat artifact), so localStorage is the right tool here.
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions))
  }, [sessions])

  // Ensure there's always at least one active session to chat in.
  useEffect(() => {
    if (sessions.length === 0) {
      handleNewChat()
    } else if (!activeSessionId) {
      setActiveSessionId(sessions[0].id)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function handleNewChat() {
    const newSession = { id: crypto.randomUUID(), title: 'New chat', messages: [] }
    setSessions((prev) => [newSession, ...prev])
    setActiveSessionId(newSession.id)
    setActiveTab('chat')
  }

  function handleDeleteSession(id) {
    setSessions((prev) => prev.filter((s) => s.id !== id))
    if (activeSessionId === id) {
      setActiveSessionId(null)
    }
  }

  function setMessagesForActiveSession(updater) {
    setSessions((prev) =>
      prev.map((session) => {
        if (session.id !== activeSessionId) return session
        const nextMessages = typeof updater === 'function' ? updater(session.messages) : updater
        // Title the session after the first user question, for a readable sidebar.
        const title =
          session.title === 'New chat' && nextMessages[0]?.role === 'user'
            ? nextMessages[0].content.slice(0, 40)
            : session.title
        return { ...session, messages: nextMessages, title }
      }),
    )
  }

  const activeSession = sessions.find((s) => s.id === activeSessionId)

  return (
    <div className="flex h-screen w-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 bg-sidebar flex flex-col">
        <div className="px-4 py-4 border-b border-white/10">
          <p className="text-white font-semibold text-sm tracking-tight">Multimodal RAG</p>
          <p className="text-white/40 text-xs mt-0.5">Ask questions grounded in your files</p>
        </div>

        <nav className="flex gap-1 px-3 pt-3">
          <TabButton
            icon={MessagesSquare}
            label="Chat"
            active={activeTab === 'chat'}
            onClick={() => setActiveTab('chat')}
          />
          <TabButton
            icon={LineChart}
            label="Evaluation"
            active={activeTab === 'evaluation'}
            onClick={() => setActiveTab('evaluation')}
          />
        </nav>

        {activeTab === 'chat' && (
          <ChatHistorySidebar
            sessions={sessions}
            activeSessionId={activeSessionId}
            onSelect={setActiveSessionId}
            onNewChat={handleNewChat}
            onDelete={handleDeleteSession}
          />
        )}
      </aside>

      {/* Main content */}
      <main className="flex-1 flex flex-col min-w-0">
        {activeTab === 'chat' ? (
          <>
            <div className="border-b border-line px-6 py-4">
              <FileUpload />
            </div>
            {activeSession ? (
              <ChatWindow
                key={activeSession.id}
                messages={activeSession.messages}
                setMessages={setMessagesForActiveSession}
                onViewSources={setViewingSources}
              />
            ) : (
              <div className="flex-1 flex items-center justify-center text-muted text-sm">
                Start a new chat to begin.
              </div>
            )}
          </>
        ) : (
          <EvaluationDashboard />
        )}
      </main>

      {viewingSources && (
        <SourceViewer sources={viewingSources} onClose={() => setViewingSources(null)} />
      )}
    </div>
  )
}

function TabButton({ icon: Icon, label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors
        ${active ? 'bg-white/10 text-white' : 'text-white/50 hover:text-white/80'}`}
    >
      <Icon className="w-3.5 h-3.5" />
      {label}
    </button>
  )
}

function loadSessionsFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}
