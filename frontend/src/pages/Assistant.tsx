import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { getDocuments } from '../services/documentService'
import { getConversationMessages, sendMessageStream, sendMultiAgentStream, deleteMessage, deleteConversation } from '../services/chatService'
import type { Document } from '../types/document'
import type { ChatSource } from '../types/chat'
import ReactMarkdown from 'react-markdown'
import remarkMath from 'remark-math'
import rehypeKatex from 'rehype-katex'
import 'katex/dist/katex.min.css'
import ConversationHistory from '../components/ConversationHistory'

interface Message {
  id?: number
  role: 'user' | 'assistant'
  content: string
  sources?: ChatSource[]
  error?: string
  retrying?: boolean
}

interface ChatSession {
  id: string
  documentId: string
  documentName: string
  conversationId: string | null
  messages: Message[]
  question: string
  sending: boolean
  streamStats: { tokens: number; startTime: number } | null
  error: string | null
}

function Assistant() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [globalError, setGlobalError] = useState<string | null>(null)
  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null)
  const [refreshTrigger, setRefreshTrigger] = useState(0)
  const [useMultiAgent, setUseMultiAgent] = useState(false)
  const [fastMode, setFastMode] = useState(false)
  const [agentStatus, setAgentStatus] = useState<{agent: string; status: 'start' | 'done' | null}>({agent: '', status: null})

  // Auto-refresh on tab visibility change
  useEffect(() => {
    function handleVisibilityChange() {
      if (!document.hidden && activeSessionId) {
        setRefreshTrigger(prev => prev + 1)
      }
    }
    document.addEventListener('visibilitychange', handleVisibilityChange)
    return () => document.removeEventListener('visibilitychange', handleVisibilityChange)
  }, [activeSessionId])

  // Carrega documentos
  useEffect(() => {
    async function loadDocuments() {
      try {
        setLoading(true)
        setGlobalError(null)
        const response = await getDocuments()
        setDocuments(response.documents)
      } catch (err) {
        setGlobalError(
          err instanceof Error
            ? err.message
            : 'Não foi possível carregar os documentos.',
        )
      } finally {
        setLoading(false)
      }
    }
    loadDocuments()
  }, [])

  // Handle URL params: ?doc=<id>&analysis=<text>
  useEffect(() => {
    const docParam = searchParams.get('doc')
    const analysisParam = searchParams.get('analysis')
    if (docParam) {
      // Create or switch to session for this document
      const existingSession = sessions.find(s => s.documentId === docParam)
      if (existingSession) {
        setActiveSessionId(existingSession.id)
      } else {
        createSession(docParam)
      }
    }
    if (analysisParam && docParam) {
      const session = sessions.find(s => s.documentId === docParam)
      if (session) {
        setSessions(prev => prev.map(s => s.id === session.id ? { ...s, messages: [...s.messages, { role: 'assistant', content: analysisParam }] } : s))
      }
    }
  }, [searchParams, sessions])

  function createSession(documentId: string) {
    const doc = documents.find(d => d.document_id === documentId)
    if (!doc) return
    const newSession: ChatSession = {
      id: `session_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`,
      documentId,
      documentName: doc.filename ?? 'Documento sem nome',
      conversationId: null,
      messages: [],
      question: '',
      sending: false,
      streamStats: null,
      error: null,
    }
    setSessions(prev => [...prev, newSession])
    setActiveSessionId(newSession.id)
  }

  function getActiveSession(): ChatSession | undefined {
    return sessions.find(s => s.id === activeSessionId)
  }

  function updateSession(sessionId: string, updates: Partial<ChatSession> | ((prev: ChatSession) => Partial<ChatSession>)) {
    setSessions(prev => prev.map(s => {
      if (s.id !== sessionId) return s
      const nextUpdates = typeof updates === 'function' ? updates(s) : updates
      return { ...s, ...nextUpdates }
    }))
  }

  function closeSession(sessionId: string) {
    setSessions(prev => {
      const next = prev.filter(s => s.id !== sessionId)
      if (activeSessionId === sessionId) {
        setActiveSessionId(next.length > 0 ? next[next.length - 1].id : null)
      }
      return next
    })
  }

  async function handleDocumentSelect(documentId: string) {
    const existingSession = sessions.find(s => s.documentId === documentId)
    if (existingSession) {
      setActiveSessionId(existingSession.id)
    } else {
      createSession(documentId)
    }
  }

  async function handleNewConversation(sessionId: string) {
    const session = sessions.find(s => s.id === sessionId)
    if (!session) return
    updateSession(sessionId, { conversationId: null, messages: [], error: null })
  }

  async function handleSelectConversation(sessionId: string, conversationId: string) {
    const session = sessions.find(s => s.id === sessionId)
    if (!session) return
    updateSession(sessionId, { conversationId, messages: [], error: null })
    try {
      const response = await getConversationMessages(conversationId)
      updateSession(sessionId, { messages: response.messages.map(m => ({ id: m.id, role: m.role, content: m.content })) })
    } catch (err) {
      updateSession(sessionId, { error: err instanceof Error ? err.message : 'Erro ao carregar conversa' })
    }
  }

  async function handleDeleteConversation(sessionId: string, convId: string) {
    try {
      await deleteConversation(convId)
      const session = sessions.find(s => s.id === sessionId)
      if (session?.conversationId === convId) {
        updateSession(sessionId, { conversationId: null, messages: [] })
      }
      setRefreshTrigger(prev => prev + 1)
    } catch (err) {
      updateSession(sessionId, { error: err instanceof Error ? err.message : 'Erro ao deletar conversa' })
    }
  }

  async function handleDeleteMessage(sessionId: string, messageId: number) {
    const session = sessions.find(s => s.id === sessionId)
    if (!session?.conversationId) return
    try {
      await deleteMessage(session.conversationId, messageId)
      updateSession(sessionId, prev => ({ messages: prev.messages.filter(m => m.id !== messageId) }))
      setRefreshTrigger(prev => prev + 1)
    } catch (err) {
      updateSession(sessionId, { error: err instanceof Error ? err.message : 'Erro ao deletar mensagem' })
    }
  }

  async function handleRetry(sessionId: string, messageIndex: number) {
    const session = sessions.find(s => s.id === sessionId)
    if (!session) return
    const msg = session.messages[messageIndex]
    if (!msg || msg.role !== 'assistant' || !msg.error || session.sending) return

    updateSession(sessionId, { sending: true, error: null })
    updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === messageIndex ? { ...m, content: '', retrying: true, error: undefined } : m) }))

    const userMsg = session.messages[messageIndex - 1]
    if (!userMsg || userMsg.role !== 'user') return

    const retryStartTime = Date.now()
    updateSession(sessionId, { streamStats: { tokens: 0, startTime: retryStartTime } })

    try {
      await sendMessageStream(
        { question: userMsg.content, document_id: session.documentId, conversation_id: session.conversationId ?? undefined },
        (token) => {
          updateSession(sessionId, prev => {
            const currentStats = prev.streamStats
            return { streamStats: currentStats ? { ...currentStats, tokens: currentStats.tokens + 1 } : null }
          })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === messageIndex && m.role === 'assistant' ? { ...m, content: m.content + token, retrying: false } : m) }))
        },
        (meta) => { updateSession(sessionId, { conversationId: meta.conversation_id }) },
        (answer) => {
          updateSession(sessionId, { streamStats: null })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === messageIndex && m.role === 'assistant' ? { ...m, content: answer, retrying: false, error: undefined } : m) }))
        },
        (error) => {
          updateSession(sessionId, { streamStats: null, error })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === messageIndex && m.role === 'assistant' ? { ...m, content: '', error, retrying: false } : m) }))
        }
      )
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Erro ao obter resposta'
      updateSession(sessionId, { error: errorMsg })
      updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === messageIndex && m.role === 'assistant' ? { ...m, content: '', error: errorMsg, retrying: false } : m) }))
    } finally {
      updateSession(sessionId, { sending: false })
    }
  }

  async function handleSubmit(sessionId: string, event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const session = sessions.find(s => s.id === sessionId)
    if (!session) return

    const trimmedQuestion = session.question.trim()
    if (!trimmedQuestion || session.sending) return

    updateSession(sessionId, { sending: true, error: null, question: '' })

    const assistantMessageIndex = session.messages.length + 1
    updateSession(sessionId, prev => ({ messages: [...prev.messages, { role: 'user', content: trimmedQuestion }, { role: 'assistant', content: '', sources: [] }] }))

    const startTime = Date.now()
    updateSession(sessionId, { streamStats: { tokens: 0, startTime } })

    try {
      await sendMessageStream(
        { question: trimmedQuestion, document_id: session.documentId, conversation_id: session.conversationId ?? undefined, fast_mode: fastMode },
        (token) => {
          updateSession(sessionId, prev => {
            const currentStats = prev.streamStats
            return { streamStats: currentStats ? { ...currentStats, tokens: currentStats.tokens + 1 } : null }
          })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: m.content + token } : m) }))
        },
        (meta) => { updateSession(sessionId, { conversationId: meta.conversation_id }); setRefreshTrigger(prev => prev + 1) },
        (answer) => {
          updateSession(sessionId, { streamStats: null })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: answer } : m) }))
        },
        (error) => {
          updateSession(sessionId, { streamStats: null, error })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: '', error, retrying: false } : m) }))
        }
      )
    } catch (err) {
      updateSession(sessionId, { error: err instanceof Error ? err.message : 'Não foi possível obter uma resposta da IA.' })
      updateSession(sessionId, prev => ({ messages: prev.messages.slice(0, -2) }))
    } finally {
      updateSession(sessionId, { sending: false })
    }
  }

  async function handleMultiAgentSubmit(sessionId: string, event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const session = sessions.find(s => s.id === sessionId)
    if (!session) return

    const trimmedQuestion = session.question.trim()
    if (!trimmedQuestion || session.sending) return

    updateSession(sessionId, { sending: true, error: null, question: '' })

    const assistantMessageIndex = session.messages.length + 1
    updateSession(sessionId, prev => ({ messages: [...prev.messages, { role: 'user', content: trimmedQuestion }, { role: 'assistant', content: '', sources: [] }] }))

    const startTime = Date.now()
    updateSession(sessionId, { streamStats: { tokens: 0, startTime } })

    try {
      await sendMultiAgentStream(
        { question: trimmedQuestion, document_id: session.documentId, conversation_id: session.conversationId ?? undefined, agents: ['retriever', 'analyzer', 'synthesizer'], fast_mode: fastMode },
        (token) => {
          updateSession(sessionId, prev => {
            const currentStats = prev.streamStats
            return { streamStats: currentStats ? { ...currentStats, tokens: currentStats.tokens + 1 } : null }
          })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: m.content + token } : m) }))
        },
        (meta) => { updateSession(sessionId, { conversationId: meta.conversation_id }); setRefreshTrigger(prev => prev + 1) },
        (answer) => {
          updateSession(sessionId, { streamStats: null })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: answer } : m) }))
        },
        (error) => {
          updateSession(sessionId, { streamStats: null, error })
          updateSession(sessionId, prev => ({ messages: prev.messages.map((m, i) => i === assistantMessageIndex && m.role === 'assistant' ? { ...m, content: '', error, retrying: false } : m) }))
        },
        (agentEvent) => {
          if (agentEvent.type === 'agent_start') {
            setAgentStatus({ agent: agentEvent.agent || '', status: 'start' })
          } else if (agentEvent.type === 'agent_done') {
            setAgentStatus({ agent: agentEvent.agent || '', status: 'done' })
          }
        }
      )
    } catch (err) {
      updateSession(sessionId, { error: err instanceof Error ? err.message : 'Não foi possível obter uma resposta da IA.' })
      updateSession(sessionId, prev => ({ messages: prev.messages.slice(0, -2) }))
    } finally {
      updateSession(sessionId, { sending: false })
      setAgentStatus({ agent: '', status: null })
    }
  }

  if (loading) {
    return (
      <div className="assistant-layout">
        <div className="assistant-sidebar">
          <div className="sidebar-loading">Carregando documentos...</div>
        </div>
        <div className="assistant-chat-area">
          <div className="chat-loading">Carregando...</div>
        </div>
      </div>
    )
  }

  if (globalError && documents.length === 0) {
    return (
      <div className="assistant-layout">
        <div className="assistant-sidebar">
          <div className="error-message">{globalError}</div>
        </div>
      </div>
    )
  }

  const activeSession = getActiveSession()

  return (
    <div className="assistant-layout">
      {/* Sidebar: Documentos + Sessões ativas */}
      <aside className="assistant-sidebar">
        <div className="sidebar-section">
          <div className="sidebar-header">
            <h3>Documentos</h3>
          </div>
          {documents.length === 0 ? (
            <div className="empty-state">
              <p>Nenhum documento</p>
              <small>Envie um PDF na biblioteca</small>
            </div>
          ) : (
            <ul className="document-list">
              {documents.map((document) => {
                const hasSession = sessions.some(s => s.documentId === document.document_id)
                const isActive = activeSession?.documentId === document.document_id
                return (
                  <li
                    key={document.document_id}
                    className={`document-item ${hasSession ? 'has-session' : ''} ${isActive ? 'active' : ''}`}
                    onClick={() => handleDocumentSelect(document.document_id)}
                  >
                    <div className="document-item-icon">{document.file_type === 'excel' ? '📊' : document.file_type === 'csv' ? '📄' : '📕'}</div>
                    <div className="document-item-info">
                      <span className="document-item-name">{document.filename ?? 'Documento sem nome'}</span>
                      <span className="document-item-meta">{document.pages_count} pág · {document.chunks_count} trechos</span>
                    </div>
                    {hasSession && <span className="session-badge">{sessions.filter(s => s.documentId === document.document_id).length}</span>}
                    {isActive && <span className="document-item-check">✓</span>}
                  </li>
                )
              })}
            </ul>
          )}
        </div>

        {activeSession && (
          <div className="sidebar-section">
            <div className="sidebar-header">
              <h3>Análise</h3>
            </div>
            <button
              className="analyze-btn"
              onClick={() => navigate(`/analytics?doc=${activeSession.documentId}`)}
            >
              📊 Analisar este documento
            </button>
          </div>
        )}

        {activeSession && (
          <div className="sidebar-section">
            <ConversationHistory
              key={refreshTrigger}
              documentId={activeSession.documentId}
              onSelectConversation={(convId) => handleSelectConversation(activeSession.id, convId)}
              onNewConversation={() => handleNewConversation(activeSession.id)}
              onDeleteConversation={(convId) => handleDeleteConversation(activeSession.id, convId)}
              currentConversationId={activeSession.conversationId}
              refreshTrigger={refreshTrigger}
            />
          </div>
        )}

        {sessions.length > 1 && (
          <div className="sidebar-section">
            <div className="sidebar-header">
              <h3>Conversas ativas ({sessions.length})</h3>
            </div>
            <ul className="active-sessions-list">
              {sessions.map((session) => (
                <li key={session.id} className={`active-session-item ${session.id === activeSessionId ? 'active' : ''}`} onClick={() => setActiveSessionId(session.id)}>
                  <div className="active-session-info">
                    <span className="active-session-doc">{session.documentName}</span>
                    <span className="active-session-count">{session.messages.length} msgs</span>
                  </div>
                  <button className="close-session-btn" onClick={(e) => { e.stopPropagation(); closeSession(session.id) }}>✕</button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>

      {/* Área do Chat */}
      <main className="assistant-chat-area">
        {activeSession ? (
          <section className="chat-panel">
            <div className="chat-header">
              <div className="chat-header-info">
                <h3>Conversa com o documento</h3>
                <p>{activeSession.documentName}</p>
              </div>
              <div className="chat-header-actions">
                {activeSession.conversationId && (
                  <button className="new-chat-btn" onClick={() => handleNewConversation(activeSession.id)}>+ Nova conversa</button>
                )}
                <button className="close-chat-btn" onClick={() => closeSession(activeSession.id)} title="Fechar conversa">✕</button>
              </div>
            </div>

            <div className="chat-messages">
              {activeSession.messages.length === 0 && !activeSession.conversationId && (
                <div className="chat-welcome">
                  <span className="welcome-icon">✧</span>
                  <h3>Como posso ajudar?</h3>
                  <p>Faça uma pergunta sobre <strong>{activeSession.documentName}</strong> para começar.</p>
                </div>
              )}

              {activeSession.messages.map((message, index) => (
                <div key={index} className={`chat-message-wrapper ${message.role}`}>
                  <div className="chat-avatar">
                    {message.role === 'assistant' ? '✧' : 'U'}
                  </div>

                  <div className="chat-message-content">
                    <span className="chat-author">
                      {message.role === 'assistant' ? 'DocMind AI' : 'Você'}
                    </span>

                    <div className={`chat-message ${message.role}`}>
                      <ReactMarkdown
                        remarkPlugins={[remarkMath]}
                        rehypePlugins={[rehypeKatex]}
                      >
                        {message.content}
                      </ReactMarkdown>
                    </div>

                    {message.id && (
                      <button
                        className="delete-msg-btn"
                        onClick={() => handleDeleteMessage(activeSession.id, message.id!)}
                        disabled={activeSession.sending}
                        title="Apagar mensagem"
                      >
                        🗑️
                      </button>
                    )}

                    {message.role === 'assistant' && activeSession.streamStats && (
                      <div className="stream-stats">
                        {activeSession.streamStats.tokens > 0 && (
                          <>
                            <span>⚡ {activeSession.streamStats.tokens} tokens</span>
                            <span>·</span>
                            <span>{((Date.now() - activeSession.streamStats.startTime) / 1000).toFixed(1)}s</span>
                            <span>·</span>
                            <span>{(activeSession.streamStats.tokens / ((Date.now() - activeSession.streamStats.startTime) / 1000)).toFixed(1)} tok/s</span>
                          </>
                        )}
                      </div>
                    )}

                    {message.role === 'assistant' && message.error && (
                      <div className="message-error">
                        <span className="error-text">⚠️ {message.error}</span>
                        <button
                          className="retry-btn"
                          onClick={() => handleRetry(activeSession.id, index)}
                          disabled={message.retrying || activeSession.sending}
                        >
                          {message.retrying ? '⟳ Tentando...' : '🔄 Tentar novamente'}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {activeSession.error && <div className="chat-error">{activeSession.error}</div>}

            <div className="mode-toggle">
              <label>
                <input
                  type="checkbox"
                  checked={useMultiAgent}
                  onChange={(e) => setUseMultiAgent(e.target.checked)}
                  disabled={activeSession.sending}
                />
                Multi-agente (busca → análise → síntese)
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={fastMode}
                  onChange={(e) => setFastMode(e.target.checked)}
                  disabled={activeSession.sending}
                />
                Modo rápido (sem expansão)
              </label>
              {agentStatus.status && (
                <span className="agent-indicator">{agentStatus.agent}: {agentStatus.status === 'start' ? '⟳' : '✓'}</span>
              )}
            </div>

            <form className="chat-input-area" onSubmit={(e) => useMultiAgent ? handleMultiAgentSubmit(activeSession.id, e) : handleSubmit(activeSession.id, e)}>
              <textarea
                value={activeSession.question}
                onChange={(event) => updateSession(activeSession.id, { question: event.target.value })}
                placeholder="Digite sua pergunta sobre o documento..."
                rows={2}
                disabled={activeSession.sending}
              />
              <button type="submit" disabled={!activeSession.question.trim() || activeSession.sending}>
                {activeSession.sending ? 'Analisando...' : 'Enviar'}
              </button>
            </form>
          </section>
        ) : (
          <div className="chat-empty">
            <span className="empty-icon">✧</span>
            <h3>Selecione um documento</h3>
            <p>Escolha um documento na barra lateral para iniciar uma conversa.</p>
          </div>
        )}
      </main>
    </div>
  )
}

export default Assistant