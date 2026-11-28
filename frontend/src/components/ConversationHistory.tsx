import { useEffect, useState, useCallback } from 'react'
import { getConversations } from '../services/chatService'
import type { Conversation } from '../types/chat'

interface ConversationHistoryProps {
  documentId: string
  onSelectConversation: (conversationId: string) => void
  onNewConversation: () => void
  onDeleteConversation: (conversationId: string) => void
  currentConversationId?: string | null
  refreshTrigger?: number
}

function ConversationHistory({
  documentId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  currentConversationId,
  refreshTrigger
}: ConversationHistoryProps) {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(true)

  const loadConversations = useCallback(async () => {
    try {
      setLoading(true)
      const response = await getConversations(documentId)
      setConversations(response.conversations)
    } catch {
      // Silenciosamente falha
    } finally {
      setLoading(false)
    }
  }, [documentId])

  useEffect(() => {
    loadConversations()
  }, [documentId, loadConversations])

  useEffect(() => {
    if (refreshTrigger) {
      loadConversations()
    }
  }, [refreshTrigger, loadConversations])

  function formatDate(dateString: string) {
    const date = new Date(dateString)
    const today = new Date()
    const yesterday = new Date(today)
    yesterday.setDate(yesterday.getDate() - 1)

    if (date.toDateString() === today.toDateString()) return 'Hoje'
    if (date.toDateString() === yesterday.toDateString()) return 'Ontem'

    return date.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: '2-digit' })
  }

  return (
    <div className="conversation-history">
      <div className="conversation-history-header">
        <h4>Histórico de conversas</h4>
        <div className="conversation-header-actions">
          <button className="refresh-conversations-btn" onClick={loadConversations} disabled={loading} title="Atualizar histórico">
            ⟳
          </button>
          <button className="new-conversation-btn" onClick={onNewConversation}>
            + Nova conversa
          </button>
        </div>
      </div>

      {loading ? (
        <div className="loading-conversations">Carregando...</div>
      ) : conversations.length === 0 ? (
        <div className="no-conversations">
          <p>Nenhuma conversa ainda</p>
          <small>Comece uma nova conversa para ver o histórico</small>
        </div>
      ) : (
        <ul className="conversation-list">
          {conversations.map((conversation) => (
            <li
              key={conversation.conversation_id}
              className={`conversation-item ${conversation.conversation_id === currentConversationId ? 'active' : ''}`}
            >
              <div className="conversation-item-content" onClick={() => onSelectConversation(conversation.conversation_id)}>
                <span className="conversation-title">{conversation.title}</span>
                <span className="conversation-date">{formatDate(conversation.updated_at)}</span>
              </div>
              <button
                className="delete-conversation-btn"
                onClick={(e) => {
                  e.stopPropagation()
                  if (confirm('Apagar esta conversa?')) {
                    onDeleteConversation(conversation.conversation_id)
                  }
                }}
                title="Apagar conversa"
              >
                🗑️
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default ConversationHistory