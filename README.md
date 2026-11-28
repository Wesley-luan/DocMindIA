# DocMind IA

**Análise inteligente de documentos com RAG (Retrieval-Augmented Generation)**

DocMind IA é uma aplicação full-stack que permite fazer perguntas em linguagem natural sobre PDFs, planilhas Excel e CSVs. O sistema indexa o conteúdo dos documentos, gera embeddings e recupera trechos relevantes para fundamentar as respostas do LLM — com citações verificadas e grounding automático.

---

## 🎯 Funcionalidades Principais

| Funcionalidade | Descrição |
|----------------|-----------|
| **Upload multi-formato** | PDF, Excel (.xlsx, .xls), CSV |
| **Chat com streaming** | Respostas token-a-token via Server-Sent Events |
| **Grounding & Citações** | Verificação automática se a resposta baseia-se no documento; citações `[TRECHO X]` inseridas |
| **Analytics visual** | Gráficos de barras, linhas, dispersão e pizza para dados tabulares |
| **Histórico de conversas** | Por documento, persistido no banco |
| **Autenticação JWT** | Login/registro, refresh tokens, limite diário de tokens |
| **Múltiplos provedores LLM** | OpenAI, Gemini, Ollama, HuggingFace, NVIDIA NIM |

---

## 🏗️ Arquitetura

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Frontend      │────▶│   Backend       │────▶│   Vector Store  │
│   (React/TS)    │     │   (FastAPI)     │     │   (ChromaDB)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │
                              ▼
                      ┌─────────────────┐
                      │   LLM Providers │
                      │  (Multi-API)    │
                      └─────────────────┘
```

### Backend (FastAPI)
- **API REST** + **Streaming SSE** para chat em tempo real
- **RAG Pipeline**: chunking → embedding → retrieval → generation → grounding
- **Document Processing**: PyMuPDF (PDF), pandas (Excel/CSV)
- **Auth**: JWT (access + refresh), bcrypt, rate limiting por usuário
- **Vector Store**: ChromaDB com embeddings HuggingFace (local, grátis)

### Frontend (React 18 + TypeScript + Vite)
- **React Router** para navegação (Dashboard, Documentos, Assistente, Analytics, Perfil)
- **Streaming chat** com `fetch` + `ReadableStream`
- **SVG charts** nativos (sem dependências pesadas) — barras, linhas, dispersão, pizza
- **React Markdown** para renderização de respostas com citações

---

## 🚀 Quick Start

### Pré-requisitos
- Python 3.11+
- Node.js 18+
- (Opcional) Ollama para LLM local

### 1. Backend
```bash
cd DocMindIA
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # edite se necessário
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
# Abre em http://localhost:5173
```

### 3. Usar
1. Acesse `http://localhost:5173`
2. Registre-se / faça login
3. Vá em **Documentos** → faça upload de um PDF ou Excel
4. Vá em **Assistente IA** → selecione o documento → pergunte
5. Para gráficos: clique em **📊 Analisar este documento** no chat ou vá em **Analytics**

---

## ⚙️ Configuração de Provedores IA

O arquivo `.env` controla qual provedor usar:

```bash
# Embeddings (local, grátis, recomendado)
AI_EMBEDDING_PROVIDER=huggingface
HF_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# LLM - opções:
AI_LLM_PROVIDER=huggingface      # HF Inference API (precisa HF_API_KEY)
AI_LLM_PROVIDER=ollama           # Local via Ollama (grátis, privado)
AI_LLM_PROVIDER=openai           # OpenAI API
AI_LLM_PROVIDER=gemini           # Google Gemini API
AI_LLM_PROVIDER=nvidia           # NVIDIA NIM API
```

> **Padrão**: HuggingFace local para embeddings + Ollama para LLM (rode `ollama pull qwen3:8b`)

---

## 📁 Estrutura do Projeto

```
DocMindIA/
├── app/
│   ├── api/              # Rotas FastAPI (chat, documents, auth)
│   ├── services/         # Lógica de negócio (RAG, grounding, docs)
│   ├── database/         # ChromaDB + SQLite (conversas)
│   ├── ai/               # Provedores LLM/Embedding (factory pattern)
│   └── core/             # Config, security
├── frontend/
│   ├── src/
│   │   ├── pages/        # Dashboard, Documents, Assistant, Analytics, Profile
│   │   ├── components/   # Sidebar, Chat, Upload, Charts SVG
│   │   └── services/     # API clients (chat, documents, auth)
│   └── package.json
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔧 Scripts Úteis

```bash
# Backend
uvicorn app.main:app --reload          # Dev server
pytest tests/                          # Testes

# Frontend
npm run dev                            # Dev server (Vite)
npm run build                          # Build produção
npm run lint                           # ESLint
npm run typecheck                      # TypeScript check
npm run test                           # Vitest
```

---

## 🧪 Testes

```bash
# Backend
pytest tests/ -v

# Frontend
cd frontend && npm run test
```

---

## 📦 Deploy

### Docker (recomendado)
```dockerfile
# Dockerfile.backend
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```dockerfile
# Dockerfile.frontend
FROM node:20-alpine AS builder
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
```

### Azure / Cloud
- Configure `VITE_API_URL` no build do frontend
- Configure `CORS_ORIGINS` no backend para seu domínio
- Use managed PostgreSQL se escalar conversas (atualmente SQLite)

---

## 🛡️ Segurança

- **Senhas**: bcrypt (argon2 via `pwdlib`)
- **Tokens**: JWT HS256, access 30min + refresh 7d
- **Rate limit**: 50k tokens/dia por usuário (configurável)
- **CORS**: restrito a origens conhecidas
- **Grounding**: respostas validadas contra chunks recuperados

---

## 👨‍💻 Autor

**Wesley Luan Menezes do Carmo Cardoso**

Desenvolvedor Python com foco em backend, automação e IA aplicada.

- **Atual**: REVIO Tecnologia — Python Pleno (FastAPI, RAG, Elasticsearch, CI/CD Azure DevOps, Docker)
- **Formação**: Análise e Desenvolvimento de Sistemas — FATEC São Caetano do Sul
- **Stack**: Python, FastAPI, Docker, Azure DevOps, Kubernetes (estudo), AWS (estudo), Elasticsearch (estudo)

📫 **Contato**: [LinkedIn](https://linkedin.com/in/wesley-cardoso) • [GitHub](https://github.com/Wesley-luan)

---

## 📄 Licença

MIT — livre para uso, modificação e distribuição.

---

## 🙏 Agradecimentos

- [FastAPI](https://fastapi.tiangolo.com/) — framework web moderno
- [ChromaDB](https://www.trychroma.com/) — vector database
- [sentence-transformers](https://www.sbert.net/) — embeddings multilíngues
- [React](https://react.dev/) + [Vite](https://vitejs.dev/) — frontend rápido
- [Ollama](https://ollama.com/) — LLMs locais