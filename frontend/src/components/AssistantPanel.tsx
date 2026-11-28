
interface AssistantPanelProps {
  onAccessAssistant: () => void
}

function AssistantPanel({ onAccessAssistant }: AssistantPanelProps) {
  return (
    <div className="panel assistant-panel">
      <div className="assistant-decoration">✧</div>

      <span className="eyebrow">DOCMIND INTELLIGENCE</span>

      <h3>Seu assistente documental</h3>

      <p>
        Faça perguntas, encontre informações e compreenda
        seus documentos utilizando inteligência artificial.
      </p>

      <button
        className="assistant-button"
        onClick={onAccessAssistant}
      >
        Acessar assistente <span>→</span>
      </button>
    </div>
  )
}

export default AssistantPanel
