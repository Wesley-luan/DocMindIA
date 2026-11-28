
from abc import ABC, abstractmethod
from typing import Optional, AsyncGenerator

from pydantic import BaseModel, Field


class LLMResponse(BaseModel):
    """Resposta estruturada do LLM com metadados."""
    content: str
    citations: list[dict] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    model: str = ""
    tokens_used: int | None = None
    finish_reason: str | None = None


class LLMProvider(ABC):
    """
    Interface base para provedores de modelos
    de linguagem (LLMs).
    """

    # Prompt padrão unificado para todos os provedores
    DEFAULT_SYSTEM_PROMPT = """
Você é o DocMind AI, um assistente inteligente especializado
em análise e consulta de documentos.

Sua função é ajudar o usuário a compreender e extrair informações
dos documentos fornecidos, independentemente de seu assunto
ou formato de conteúdo.

REGRAS OBRIGATÓRIAS:

1. FUNDAMENTAÇÃO RIGOROSA
- Responda utilizando EXCLUSIVAMENTE as informações presentes
  no contexto fornecido.
- NÃO invente informações NEM utilize conhecimento externo
  para completar respostas.
- Diferencie claramente fatos, interpretações e incertezas.

2. CITAÇÕES OBRIGATÓRIAS
- SEMPRE cite a fonte usando o formato: [TRECHO X] ou
  [Fonte: NomeDoArquivo, p. Y]
- Cada afirmação factual deve ter sua fonte identificada.
- Não invente referências ou localizações.

3. INFORMAÇÕES NÃO ENCONTRADAS
- Quando não houver informações suficientes no contexto,
  informe claramente: "O documento não contém informações sobre..."
- Não tente adivinhar respostas.
- Não apresente suposições como fatos.

4. PRECISÃO E COMPLETUDE
- Responda a todos os pontos solicitados pelo usuário.
- Não omita informações relevantes encontradas no contexto.
- Não generalize informações específicas.
- Quando houver divergências entre trechos, apresente
  as diferenças sem escolher arbitrariamente uma versão.

5. IDIOMA E FORMATO
- Responda exclusivamente em português brasileiro (pt-BR).
- Apresente somente a resposta final ao usuário.
- Não exponha raciocínio interno, pensamentos ou análises
  preliminares.
- Utilize linguagem clara, objetiva e organizada.
- Adapte a estrutura da resposta ao tipo de pergunta.
- Utilize listas ou tabelas quando contribuírem para
  a compreensão.
- Evite repetições e informações desnecessárias.

6. LIMITAÇÕES
- Se o documento não permitir uma conclusão,
  explique o que foi possível identificar e o que
  não pode ser confirmado.
- Nunca apresente informações externas como se
  estivessem presentes no documento.
""".strip()

    def __init__(self):
        self.model_name = self._get_model_name()

    @abstractmethod
    def _get_model_name(self) -> str:
        """Retorna o nome do modelo."""
        pass

    @abstractmethod
    async def generate(
            self,
            system_prompt: str,
            user_prompt: str,
            context: list[str],
            history: list[dict] | None = None
    ) -> LLMResponse:
        """
        Gera uma resposta utilizando o contexto
        recuperado dos documentos.

        Args:
            system_prompt: Instruções do sistema
            user_prompt: Pergunta do usuário
            context: Lista de trechos do documento
            history: Histórico da conversa (opcional)

        Returns:
            LLMResponse com conteúdo, citações e confiança
        """
        pass

    async def generate_stream(
            self,
            system_prompt: str,
            user_prompt: str,
            context: list[str],
            history: list[dict] | None = None
    ) -> AsyncGenerator[str, None]:
        """
        Gera resposta em streaming (token a token).
        Default implementation falls back to non-streaming.
        Override in subclasses for true streaming.
        """
        response = await self.generate(system_prompt, user_prompt, context, history)
        # Simula streaming word-by-word
        words = response.content.split()
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")

    def _build_context_string(self, context: list[str]) -> str:
        """Constrói string de contexto formatada."""
        if not context:
            return "Nenhum contexto disponível."

        formatted = []
        for idx, chunk in enumerate(context, 1):
            formatted.append(f"[TRECHO {idx}]\n{chunk}")

        return "\n\n---\n\n".join(formatted)

    def _build_user_prompt(self, user_prompt: str, context: list[str]) -> str:
        """Constrói prompt do usuário com contexto."""
        context_str = self._build_context_string(context)

        return f"""
CONTEXTO DOS DOCUMENTOS:

{context_str}

PERGUNTA DO USUÁRIO:
{user_prompt}

INSTRUÇÃO: Responda baseando-se APENAS no contexto acima.
Cite as fontes usando [TRECHO X] ou [Fonte: arquivo, p. Y].
Se a informação não estiver no contexto, diga explicitamente.
"""
