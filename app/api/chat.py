
from pydantic import BaseModel, Field
from app.services.context_builder import build_context
from app.services.document_service import DocumentService
from app.services.grounding_service import GroundingService, ResponseEnforcer
from app.services.markdown_normalizer import normalize_markdown_structure
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from uuid import uuid4
from app.api.auth import get_current_user
from app.core.config import settings
import json

from app.database.conversation_db import ConversationDatabase
router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)

# Inicializa o serviço de grounding
grounding_service = GroundingService(min_confidence=0.6)


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        description="Pergunta sobre os documentos indexados."
    )

    conversation_id: str | None = Field(
        default=None,
        description="Identificador da conversa para continuidade do histórico."
    )

    document_id: str | None = Field(
        default=None,
        description="Identificador opcional do documento."
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Quantidade de trechos relevantes."
    )

    fast_mode: bool = Field(
        default=False,
        description="Usa busca rápida (sem expansão de consulta) para resposta mais rápida."
    )


@router.post("/")
async def chat(
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="A pergunta não pode estar vazia."
        )

    conversation_db = ConversationDatabase()

    # Verifica limite diário de tokens
    can_use, used_today, remaining = conversation_db.check_token_limit(
        user["id"], settings.DAILY_TOKEN_LIMIT
    )
    if not can_use:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Limite diário de tokens atingido",
                "used_today": used_today,
                "daily_limit": settings.DAILY_TOKEN_LIMIT,
                "remaining": remaining
            }
        )

    is_new_conversation = request.conversation_id is None

    if is_new_conversation:
        conversation_id = str(uuid4())
        history = []
        # Cria conversa IMEDIATAMENTE para aparecer no histórico
        conversation_db.create_conversation(
            conversation_id=conversation_id,
            title=request.question[:80],
            user_id=user["id"],
            document_id=request.document_id
        )
        # Salva mensagem do usuário já
        conversation_db.save_message(
            conversation_id=conversation_id,
            role="user",
            content=request.question
        )
    else:
        conversation_id = request.conversation_id

        if not conversation_db.conversation_exists(
                conversation_id,
                user["id"]
        ):
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada."
            )

        history = conversation_db.get_history(
            conversation_id,
            user["id"]
        )
        # Salva mensagem do usuário
        conversation_db.save_message(
            conversation_id=conversation_id,
            role="user",
            content=request.question
        )
      

    document_service = DocumentService()

    # 1. Recupera os trechos relevantes
    try:
        if request.fast_mode:
            retrieved_chunks = await document_service.search_documents_fast(
                query=request.question,
                user_id=user["id"],
                top_k=request.top_k,
                document_id=request.document_id
            )
        else:
            retrieved_chunks = await document_service.search_documents(
                query=request.question,
                user_id=user["id"],
                top_k=request.top_k,
                document_id=request.document_id
            )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # 2. Verifica se existem informações para responder
    if not retrieved_chunks:
        raise HTTPException(
            status_code=404,
            detail="Nenhum trecho relevante foi encontrado."
        )

    # 3. Prepara o contexto com evidências técnicas
    context = build_context(retrieved_chunks)
    print("\n========== CONTEXTO ENVIADO AO LLM ==========")

    for item in context:
        print(item)
        print("-" * 80)

    print("========== FIM DO CONTEXTO ==========\n")
    sources = []

    for chunk in retrieved_chunks:
        metadata = chunk["metadata"]

        sources.append({
            "filename": metadata.get("filename", "Documento"),
            "page": metadata.get("page"),
            "chunk_index": metadata.get("chunk_index"),
            "distance": chunk["distance"],
            "content": chunk["content"]
        })

    # 4. Define as instruções do modelo
    system_prompt = """
Você é o DocMind AI. Responda SOMENTE com informações do contexto.
Se não houver no contexto: "Não encontrei essa informação no documento."

REGRAS:
1. Fundamentação exclusiva no contexto — nada de conhecimento externo.
2. Precisão: responda todos os pontos, não omita, não generalize.
3. Português brasileiro, direto e natural — sem frases robóticas.
4. Sem raciocínio interno, apenas resposta final.

ESTRUTURA MARKDOWN:
- SEMPRE use markdown. Múltiplas partes (a,b,c...): TODAS como headers `## a)`, `## b)`...
- **Perguntas distintas: separe com header `### Pergunta 1`, `### Pergunta 2`...**
- Formato: linha em branco ANTES e DEPOIS de cada `##` e `###`.
- Bullets (• ou -) para listas.
- Negrito só em 2-3 termos-chave isolados.
- Código inline `assim`, blocos para fórmulas longas.
- NÃO use `---`/`***` — só linha em branco.
- ERRADO: `a) Texto` → CORRETO: `## a) Texto`
- ERRADO: `## b)\nTexto` → CORRETO: `## b)\n\nTexto`

Limitação: se o documento não permite conclusão, diga o que foi possível e o que não.
"""

    # 5. Gera a resposta utilizando o LLM configurado
    try:
        llm_response = await document_service.providers.llm.generate(
            system_prompt=system_prompt,
            user_prompt=request.question,
            context=context,
            history=history
        )

        # Extrai o conteúdo da resposta estruturada
        answer = llm_response.content

        # 6. Verifica fundamentação (grounding) da resposta
        grounding_result = grounding_service.check_grounding(
            answer=answer,
            context_chunks=retrieved_chunks,
            question=request.question
        )

        # 7. Aplica enforcer de citações e avisos
        enforced_answer = ResponseEnforcer.enforce_citation_format(
            answer=grounding_result.answer,
            sources=sources
        )
        final_answer = ResponseEnforcer.add_disclaimer_if_needed(
            answer=enforced_answer,
            confidence=grounding_result.confidence_score
        )
        # 8. Normaliza estrutura markdown
        final_answer = normalize_markdown_structure(final_answer)

        # Salva resposta do assistente
        conversation_db.save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=final_answer
        )

        # Registra uso de tokens
        if llm_response.tokens_used:
            conversation_db.add_token_usage(user["id"], llm_response.tokens_used)
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível gerar uma resposta com o provedor LLM."
        ) from error

    return {
        "conversation_id": conversation_id,
        "question": request.question,
        "answer": final_answer,
        "sources": sources,
        "retrieved_chunks": len(retrieved_chunks),
        "grounding": {
            "is_grounded": grounding_result.is_grounded,
            "confidence_score": grounding_result.confidence_score,
            "unsupported_claims_count": len(grounding_result.unsupported_claims),
            "has_citations": len(grounding_result.answer) > 0 and "[TRECHO" in grounding_result.answer
        },
        "model": llm_response.model,
        "tokens_used": llm_response.tokens_used,
        "user_id": user["id"]
    }


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):
    """Streaming chat endpoint - returns Server-Sent Events."""

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="A pergunta não pode estar vazia."
        )

    conversation_db = ConversationDatabase()

    # Verifica limite diário de tokens
    can_use, used_today, remaining = conversation_db.check_token_limit(
        user["id"], settings.DAILY_TOKEN_LIMIT
    )
    if not can_use:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Limite diário de tokens atingido",
                "used_today": used_today,
                "daily_limit": settings.DAILY_TOKEN_LIMIT,
                "remaining": remaining
            }
        )

    is_new_conversation = request.conversation_id is None

    if is_new_conversation:
        conversation_id = str(uuid4())
        history = []
        # Cria conversa IMEDIATAMENTE para aparecer no histórico
        conversation_db.create_conversation(
            conversation_id=conversation_id,
            title=request.question[:80],
            user_id=user["id"],
            document_id=request.document_id
        )
        conversation_db.save_message(
            conversation_id=conversation_id,
            role="user",
            content=request.question
        )
    else:
        conversation_id = request.conversation_id

        if not conversation_db.conversation_exists(
                conversation_id,
                user["id"]
        ):
            raise HTTPException(
                status_code=404,
                detail="Conversa não encontrada."
            )

        history = conversation_db.get_history(
            conversation_id,
            user["id"]
        )
        conversation_db.save_message(
            conversation_id=conversation_id,
            role="user",
            content=request.question
        )

    document_service = DocumentService()

    # 1. Recupera os trechos relevantes
    try:
        if request.fast_mode:
            retrieved_chunks = await document_service.search_documents_fast(
                query=request.question,
                user_id=user["id"],
                top_k=request.top_k,
                document_id=request.document_id
            )
        else:
            retrieved_chunks = await document_service.search_documents(
                query=request.question,
                user_id=user["id"],
                top_k=request.top_k,
                document_id=request.document_id
            )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if not retrieved_chunks:
        raise HTTPException(
            status_code=404,
            detail="Nenhum trecho relevante foi encontrado."
        )

    # 2. Prepara o contexto
    context = build_context(retrieved_chunks)
    sources = []

    for chunk in retrieved_chunks:
        metadata = chunk["metadata"]
        sources.append({
            "filename": metadata.get("filename", "Documento"),
            "page": metadata.get("page"),
            "chunk_index": metadata.get("chunk_index"),
            "distance": chunk["distance"],
            "content": chunk["content"]
        })

    # 3. System prompt
    system_prompt = """
    Você é o DocMind AI, um assistente inteligente especializado
    em análise e consulta de documentos.

    Sua função é ajudar o usuário a compreender e extrair informações
    dos documentos fornecidos, independentemente de seu assunto
    ou formato de conteúdo.

    REGRAS OBRIGATÓRIAS:

    1. FUNDAMENTAÇÃO
    - Responda utilizando exclusivamente as informações presentes
      no contexto fornecido.
    - Não invente informações nem utilize conhecimento externo
      para completar respostas.
    - Diferencie claramente fatos, interpretações e incertezas.

    2. INFORMAÇÕES NÃO ENCONTRADAS
    - Quando não houver informações suficientes no contexto,
      informe claramente essa limitação.
    - Não tente adivinhar respostas.
    - Não apresente suposições como fatos.

    3. COMPREENSÃO DOCUMENTAL
    - Considere o contexto completo antes de responder.
    - Relacione informações presentes em diferentes trechos
      quando isso for necessário para responder.
    - Preserve nomes, datas, valores, quantidades e demais
      informações exatamente como aparecem no documento.
    - Considere tabelas, listas, definições e relações entre
      informações quando estiverem presentes no contexto.

    4. PRECISÃO E COMPLETUDE
    - Responda a todos os pontos solicitados pelo usuário.
    - Não omita informações relevantes encontradas no contexto.
    - Não generalize informações específicas.
    - Quando houver divergências entre trechos, apresente
      as diferenças sem escolher arbitrariamente uma versão.

    5. REFERÊNCIAS
    - Sempre que possível, identifique o arquivo e a página
      que sustentam as informações apresentadas.
    - Não invente referências ou localizações.

    6. IDIOMA E FORMATO
    - Responda exclusivamente em português brasileiro (pt-BR).
    - Todas as respostas, títulos, listas, tabelas e explicações
      devem estar em português brasileiro.
    - Nunca inicie respostas em inglês, mesmo que seu processo
      interno utilize outro idioma.
    - Não traduza nomes próprios, termos técnicos ou nomes
      de tecnologias quando a tradução não for adequada.
    - Apresente somente a resposta final ao usuário.
    - Não exponha raciocínio interno, pensamentos, análises
      preliminares, tentativas ou etapas internas de resolução.
    - Utilize linguagem clara, objetiva e organizada.
    - Adapte a estrutura da resposta ao tipo de pergunta.
    - **Prefira listas com bullets (•) e texto estruturado em vez de tabelas markdown.**
    - Se usar tabela, use formato simples sem pipes excessivos.
    - Evite repetições e informações desnecessárias.
    - Não repita cabeçalhos como "Resumo do Documento" ou "Todas as informações acima foram extraídas".
    - **SEJA DIRETO E NATURAL: responda como um assistente humano, não como relatório técnico.**
    - **EVITE:** "Com base no arquivo X...", "Informações complementares encontradas...", "Detalhamento dos gastos:", frases robóticas.
    - **PREFIRA:** "Você gastou R$ 2.800 no período (05 a 09/01): aluguel R$ 1.500, mercado R$ 800, transporte R$ 300, lazer R$ 200. Sua receita foi R$ 5.000 (salário), sobraram R$ 2.200."

    7. ESTRUTURA MARKDOWN OBRIGATÓRIA
    - **SEMPRE use markdown** para estruturar a resposta.
    - Para perguntas com múltiplas partes (a, b, c, d...), **TODAS** as partes devem ser headers `## a)`, `## b)`, `## c)`... — inclusive a primeira.
    - **Formato obrigatório:**
      ## a) Título
      Texto...

      ## b) Título
      Texto...
    - **Regra:** linha em branco ANTES e DEPOIS de cada header `##`.
    - Use bullets (• ou -) para listas.
    - Negrito APENAS para termos-chave isolados (máx. 2-3).
    - Código inline `assim` para fórmulas curtas, blocos para longas.
    - **NÃO escreva texto corrido sem estrutura.**
    - **Cada item em nova linha.**
    - **NÃO use `---` ou `***` — apenas linha em branco.**
    - **EXEMPLO ERRADO:** `a) Explique` → **CORRETO:** `## a) Explique`
    - **EXEMPLO ERRADO:** `## b)\nTexto` → **CORRETO:** `## b)\n\nTexto`

    8. LIMITAÇÕES
    - Se o documento não permitir uma conclusão,
      explique o que foi possível identificar e o que
      não pode ser confirmado.
    - Nunca apresente informações externas como se
      estivessem presentes no documento.
    """

    async def event_generator():
        """Gera eventos SSE com tokens da resposta."""
        full_answer = ""

        # Envia metadados iniciais
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conversation_id, 'sources': sources})}\n\n"

        try:
            # Stream tokens from LLM
            async for token in document_service.providers.llm.generate_stream(
                system_prompt=system_prompt,
                user_prompt=request.question,
                context=context,
                history=history
            ):
                full_answer += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            # Apply grounding and formatting
            grounding_result = GroundingService(min_confidence=0.6).check_grounding(
                answer=full_answer,
                context_chunks=retrieved_chunks,
                question=request.question
            )
            enforced_answer = ResponseEnforcer.enforce_citation_format(
                answer=grounding_result.answer,
                sources=sources
            )
            final_answer = ResponseEnforcer.add_disclaimer_if_needed(
                answer=enforced_answer,
                confidence=grounding_result.confidence_score
            )
            # Normalize markdown structure
            final_answer = normalize_markdown_structure(final_answer)

            # Salva resposta do assistente
            conversation_db.save_message(
                conversation_id=conversation_id,
                role="assistant",
                content=final_answer
            )

            # Send final event with complete answer and metadata
            yield f"data: {json.dumps({'type': 'done', 'answer': final_answer, 'grounding': {
                'is_grounded': grounding_result.is_grounded,
                'confidence_score': grounding_result.confidence_score
            }})}\n\n"

        except Exception as error:
            yield f"data: {json.dumps({'type': 'error', 'message': str(error)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/conversations")
async def list_conversations(
    document_id: str | None = None,
    user: dict = Depends(get_current_user)
):
    """Lista conversas do usuário, opcionalmente filtradas por documento."""
    conversation_db = ConversationDatabase()
    conversations = conversation_db.list_conversations(
        user_id=user["id"],
        document_id=document_id
    )
    return {"conversations": conversations}


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    user: dict = Depends(get_current_user)
):
    """Retorna mensagens de uma conversa."""
    conversation_db = ConversationDatabase()

    if not conversation_db.conversation_exists(conversation_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

    messages = conversation_db.get_history(conversation_id, user["id"])
    return {"messages": messages}


# === Profile Endpoints ===

@router.get("/profile/usage")
async def get_token_usage(
    user: dict = Depends(get_current_user)
):
    """Retorna uso de tokens do usuário hoje."""
    conversation_db = ConversationDatabase()
    used_today = conversation_db.get_daily_token_usage(user["id"])
    return {
        "used_today": used_today,
        "daily_limit": settings.DAILY_TOKEN_LIMIT,
        "remaining": max(0, settings.DAILY_TOKEN_LIMIT - used_today),
        "can_use": used_today < settings.DAILY_TOKEN_LIMIT
    }


@router.get("/profile")
async def get_profile(
    user: dict = Depends(get_current_user)
):
    """Retorna perfil do usuário."""
    conversation_db = ConversationDatabase()
    profile = conversation_db.get_user_profile(user["id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return profile


class UpdateProfileRequest(BaseModel):
    name: str | None = None
    email: str | None = None


@router.put("/profile")
async def update_profile(
    request: UpdateProfileRequest,
    user: dict = Depends(get_current_user)
):
    """Atualiza perfil do usuário."""
    conversation_db = ConversationDatabase()
    profile = conversation_db.update_user_profile(
        user["id"],
        name=request.name,
        email=request.email
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return profile


# === Message Deletion Endpoints ===

class DeleteMessagesRequest(BaseModel):
    message_ids: list[int]


@router.delete("/conversations/{conversation_id}/messages")
async def delete_messages(
    conversation_id: str,
    request: DeleteMessagesRequest,
    user: dict = Depends(get_current_user)
):
    """Deleta múltiplas mensagens de uma conversa."""
    conversation_db = ConversationDatabase()

    if not conversation_db.conversation_exists(conversation_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

    deleted_count = conversation_db.delete_messages(request.message_ids, user["id"])
    return {"deleted": deleted_count, "message_ids": request.message_ids}


@router.delete("/conversations/{conversation_id}/messages/{message_id}")
async def delete_single_message(
    conversation_id: str,
    message_id: int,
    user: dict = Depends(get_current_user)
):
    """Deleta uma mensagem específica de uma conversa."""
    conversation_db = ConversationDatabase()

    if not conversation_db.conversation_exists(conversation_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

    deleted = conversation_db.delete_message(message_id, user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    return {"deleted": True, "message_id": message_id}


# === Multi-Agent Orchestration Endpoint ===

class MultiAgentRequest(BaseModel):
    question: str = Field(min_length=1, description="Pergunta complexa que pode requerer múltiplas buscas")
    conversation_id: str | None = Field(default=None)
    document_id: str | None = Field(default=None)
    top_k: int = Field(default=5, ge=1, le=10)
    agents: list[str] = Field(default=["retriever", "analyzer", "synthesizer"])
    fast_mode: bool = Field(default=False, description="Usa busca rápida (sem expansão de consulta) para resposta mais rápida.")


async def run_agent_retriever(document_service: DocumentService, query: str, user_id: str, document_id: str | None, top_k: int):
    """Agente 1: Recupera trechos relevantes."""
    chunks = await document_service.search_documents(
        query=query, user_id=user_id, top_k=top_k, document_id=document_id
    )
    return {"agent": "retriever", "chunks": chunks, "count": len(chunks)}


async def run_agent_analyzer(retrieved_chunks: list[dict], question: str):
    """Agente 2: Analisa e estrutura os trechos recuperados."""
    context = build_context(retrieved_chunks)
    return {"agent": "analyzer", "context": context, "chunk_count": len(retrieved_chunks)}


async def run_agent_synthesizer(llm, system_prompt: str, question: str, context: list, history: list):
    """Agente 3: Sintetiza resposta final."""
    response = await llm.generate(
        system_prompt=system_prompt,
        user_prompt=question,
        context=context,
        history=history
    )
    return {"agent": "synthesizer", "answer": response.content, "tokens": response.tokens_used}


@router.post("/multi-agent")
async def chat_multi_agent(
    request: MultiAgentRequest,
    user: dict = Depends(get_current_user)
):
    """Multi-agent streaming chat - runs retriever, analyzer, synthesizer in parallel where possible."""

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")

    conversation_db = ConversationDatabase()

    # Verifica limite diário de tokens
    can_use, used_today, remaining = conversation_db.check_token_limit(
        user["id"], settings.DAILY_TOKEN_LIMIT
    )
    if not can_use:
        raise HTTPException(
            status_code=429,
            detail={"message": "Limite diário de tokens atingido", "used_today": used_today, "daily_limit": settings.DAILY_TOKEN_LIMIT, "remaining": remaining}
        )

    is_new_conversation = request.conversation_id is None

    if is_new_conversation:
        conversation_id = str(uuid4())
        history = []
        conversation_db.create_conversation(
            conversation_id=conversation_id,
            title=request.question[:80],
            user_id=user["id"],
            document_id=request.document_id
        )
        conversation_db.save_message(conversation_id=conversation_id, role="user", content=request.question)
    else:
        conversation_id = request.conversation_id
        if not conversation_db.conversation_exists(conversation_id, user["id"]):
            raise HTTPException(status_code=404, detail="Conversa não encontrada.")
        history = conversation_db.get_history(conversation_id, user["id"])
        conversation_db.save_message(conversation_id=conversation_id, role="user", content=request.question)

    document_service = DocumentService()

    async def event_generator():
        full_answer = ""

        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conversation_id, 'agents': request.agents})}\n\n"

        try:
            # Fase 1: Retriever (sempre executa primeiro)
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': 'retriever', 'message': 'Buscando trechos relevantes...'})}\n\n"
            if request.fast_mode:
                retrieved_chunks = await document_service.search_documents_fast(
                    query=request.question, user_id=user["id"], top_k=request.top_k, document_id=request.document_id
                )
            else:
                retrieved_chunks = await document_service.search_documents(
                    query=request.question, user_id=user["id"], top_k=request.top_k, document_id=request.document_id
                )

            if not retrieved_chunks:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Nenhum trecho relevante encontrado.'})}\n\n"
                return

            yield f"data: {json.dumps({'type': 'agent_done', 'agent': 'retriever', 'count': len(retrieved_chunks)})}\n\n"

            sources = []
            for chunk in retrieved_chunks:
                metadata = chunk["metadata"]
                sources.append({
                    "filename": metadata.get("filename", "Documento"),
                    "page": metadata.get("page"),
                    "chunk_index": metadata.get("chunk_index"),
                    "distance": chunk["distance"],
                    "content": chunk["content"]
                })

            # Fase 2: Analyzer (pode rodar em paralelo se houver múltiplas queries)
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': 'analyzer', 'message': 'Analisando e estruturando contexto...'})}\n\n"
            context = build_context(retrieved_chunks)
            yield f"data: {json.dumps({'type': 'agent_done', 'agent': 'analyzer', 'context_chunks': len(context)})}\n\n"

            # Fase 3: Synthesizer - gera resposta com streaming
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': 'synthesizer', 'message': 'Gerando resposta...'})}\n\n"

            system_prompt = """
Você é o DocMind AI. Responda SOMENTE com informações do contexto.
Se não houver no contexto: "Não encontrei essa informação no documento."

REGRAS:
1. Fundamentação exclusiva no contexto — nada de conhecimento externo.
2. Precisão: responda todos os pontos, não omita, não generalize.
3. Português brasileiro, direto e natural — sem frases robóticas.
4. Sem raciocínio interno, apenas resposta final.

ESTRUTURA MARKDOWN:
- SEMPRE use markdown. Múltiplas partes (a,b,c...): TODAS como headers `## a)`, `## b)`...
- **Perguntas distintas: separe com header `### Pergunta 1`, `### Pergunta 2`...**
- Formato: linha em branco ANTES e DEPOIS de cada `##` e `###`.
- Bullets (• ou -) para listas.
- Negrito só em 2-3 termos-chave isolados.
- Código inline `assim`, blocos para fórmulas longas.
- NÃO use `---`/`***` — só linha em branco.
- ERRADO: `a) Texto` → CORRETO: `## a) Texto`
- ERRADO: `## b)\nTexto` → CORRETO: `## b)\n\nTexto`

Limitação: se o documento não permite conclusão, diga o que foi possível e o que não.
"""

            async for token in document_service.providers.llm.generate_stream(
                system_prompt=system_prompt,
                user_prompt=request.question,
                context=context,
                history=history
            ):
                full_answer += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            # Grounding e formatação
            grounding_result = GroundingService(min_confidence=0.6).check_grounding(
                answer=full_answer, context_chunks=retrieved_chunks, question=request.question
            )
            enforced_answer = ResponseEnforcer.enforce_citation_format(answer=grounding_result.answer, sources=sources)
            final_answer = ResponseEnforcer.add_disclaimer_if_needed(answer=enforced_answer, confidence=grounding_result.confidence_score)
            # Normalize markdown structure
            final_answer = normalize_markdown_structure(final_answer)

            conversation_db.save_message(conversation_id=conversation_id, role="assistant", content=final_answer)

            yield f"data: {json.dumps({'type': 'agent_done', 'agent': 'synthesizer'})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'answer': final_answer, 'sources': sources, 'grounding': {'is_grounded': grounding_result.is_grounded, 'confidence_score': grounding_result.confidence_score}})}\n\n"

        except Exception as error:
            yield f"data: {json.dumps({'type': 'error', 'message': str(error)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"}
    )


# === Multi-Document Parallel Query Endpoint ===

class MultiDocumentRequest(BaseModel):
    question: str = Field(min_length=1, description="Pergunta para múltiplos documentos")
    document_ids: list[str] = Field(min_length=1, max_length=10, description="Lista de IDs dos documentos")
    top_k: int = Field(default=5, ge=1, le=10)


async def process_single_document(
    document_service: DocumentService,
    question: str,
    document_id: str,
    user_id: str,
    top_k: int,
    history: list
) -> dict:
    """Processa uma pergunta para um único documento."""
    try:
        retrieved_chunks = await document_service.search_documents(
            query=question, user_id=user_id, top_k=top_k, document_id=document_id
        )

        if not retrieved_chunks:
            return {
                "document_id": document_id,
                "filename": "Desconhecido",
                "success": False,
                "error": "Nenhum trecho relevante encontrado.",
                "answer": "",
                "sources": []
            }

        context = build_context(retrieved_chunks)

        sources = []
        filename = "Desconhecido"
        for chunk in retrieved_chunks:
            metadata = chunk["metadata"]
            if filename == "Desconhecido":
                filename = metadata.get("filename", "Desconhecido")
            sources.append({
                "filename": metadata.get("filename", "Documento"),
                "page": metadata.get("page"),
                "chunk_index": metadata.get("chunk_index"),
                "distance": chunk["distance"],
                "content": chunk["content"]
            })

        system_prompt = """
Você é o DocMind AI. Responda SOMENTE com informações do contexto.
Se não houver no contexto: "Não encontrei essa informação no documento."

REGRAS:
1. Fundamentação exclusiva no contexto — nada de conhecimento externo.
2. Precisão: responda todos os pontos, não omita, não generalize.
3. Português brasileiro, direto e natural — sem frases robóticas.
4. Sem raciocínio interno, apenas resposta final.

ESTRUTURA MARKDOWN:
- SEMPRE use markdown. Múltiplas partes (a,b,c...): TODAS como headers `## a)`, `## b)`...
- **Perguntas distintas: separe com header `### Pergunta 1`, `### Pergunta 2`...**
- Formato: linha em branco ANTES e DEPOIS de cada `##` e `###`.
- Bullets (• ou -) para listas.
- Negrito só em 2-3 termos-chave isolados.
- Código inline `assim`, blocos para fórmulas longas.
- NÃO use `---`/`***` — só linha em branco.
- ERRADO: `a) Texto` → CORRETO: `## a) Texto`
- ERRADO: `## b)\nTexto` → CORRETO: `## b)\n\nTexto`

Limitação: se o documento não permite conclusão, diga o que foi possível e o que não.
"""

        llm_response = await document_service.providers.llm.generate(
            system_prompt=system_prompt,
            user_prompt=question,
            context=context,
            history=history
        )

        answer = llm_response.content

        grounding_result = GroundingService(min_confidence=0.6).check_grounding(
            answer=answer, context_chunks=retrieved_chunks, question=question
        )
        enforced_answer = ResponseEnforcer.enforce_citation_format(answer=grounding_result.answer, sources=sources)
        final_answer = ResponseEnforcer.add_disclaimer_if_needed(answer=enforced_answer, confidence=grounding_result.confidence_score)
        final_answer = normalize_markdown_structure(final_answer)

        return {
            "document_id": document_id,
            "filename": filename,
            "success": True,
            "answer": final_answer,
            "sources": sources,
            "grounding": {
                "is_grounded": grounding_result.is_grounded,
                "confidence_score": grounding_result.confidence_score
            },
            "tokens_used": llm_response.tokens_used
        }
    except Exception as e:
        return {
            "document_id": document_id,
            "filename": "Desconhecido",
            "success": False,
            "error": str(e),
            "answer": "",
            "sources": []
        }


@router.post("/multi-document")
async def chat_multi_document(
    request: MultiDocumentRequest,
    user: dict = Depends(get_current_user)
):
    """Processa a mesma pergunta em múltiplos documentos em paralelo, retorna respostas individuais."""

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")

    if not request.document_ids or len(request.document_ids) > 10:
        raise HTTPException(status_code=400, detail="Forneça 1 a 10 documentos.")

    conversation_db = ConversationDatabase()

    # Verifica limite de tokens
    can_use, used_today, remaining = conversation_db.check_token_limit(
        user["id"], settings.DAILY_TOKEN_LIMIT
    )
    if not can_use:
        raise HTTPException(
            status_code=429,
            detail={"message": "Limite diário de tokens atingido", "used_today": used_today, "daily_limit": settings.DAILY_TOKEN_LIMIT, "remaining": remaining}
        )

    document_service = DocumentService()

    async def event_generator():
        # Para multi-document, não cria conversa única - cada doc é independente
        history = []

        yield f"data: {json.dumps({'type': 'meta', 'document_ids': request.document_ids, 'total': len(request.document_ids)})}\n\n"

        # Processa todos os documentos em paralelo
        tasks = [
            process_single_document(
                document_service, request.question, doc_id, user["id"], request.top_k, history
            )
            for doc_id in request.document_ids
        ]

        # Executa em paralelo e envia resultados conforme completam
        import asyncio
        for coro in asyncio.as_completed(tasks):
            result = await coro
            if result["success"]:
                yield f"data: {json.dumps({'type': 'document_done', **result})}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'document_error', 'document_id': result['document_id'], 'filename': result['filename'], 'error': result['error']})}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'message': 'Todos os documentos processados.'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"}
    )


# === Conversation Deletion Endpoint ===

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user: dict = Depends(get_current_user)
):
    """Deleta uma conversa inteira (e suas mensagens)."""
    conversation_db = ConversationDatabase()

    if not conversation_db.conversation_exists(conversation_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

    with conversation_db.get_connection() as conn:
        conn.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, user["id"])
        )
    return {"deleted": True, "conversation_id": conversation_id}
