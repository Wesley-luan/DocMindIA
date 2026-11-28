"""
Serviço de verificação de fundamentação (grounding) para respostas do LLM.
Garante que as respostas estejam ancoradas no contexto recuperado.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.services.context_builder import build_context


@dataclass
class GroundingResult:
    """Resultado da verificação de fundamentação."""
    is_grounded: bool
    answer: str
    missing_citations: list[str]
    unsupported_claims: list[str]
    confidence_score: float  # 0.0 a 1.0


class GroundingService:
    """
    Verifica se a resposta do LLM está fundamentada no contexto fornecido.
    """

    # Padrões para detectar citações no formato esperado
    CITATION_PATTERN = re.compile(r'\[(?:TRECHO|Documento|Fonte)\s+\d+\]')
    PAGE_PATTERN = re.compile(r'(?:página|p\.)\s*(\d+)', re.IGNORECASE)
    FILE_PATTERN = re.compile(r'(?:arquivo|arquivo:|documento)\s*([^\n,]+)', re.IGNORECASE)

    def __init__(self, min_confidence: float = 0.7):
        self.min_confidence = min_confidence

    def extract_citations(self, answer: str) -> list[dict]:
        """
        Extrai citações da resposta.
        Retorna lista de dicionários com informações de citação.
        """
        citations = []

        # Busca referências diretas a trechos
        trecho_refs = re.findall(r'\[TRECHO\s+(\d+)\]', answer, re.IGNORECASE)
        for num in trecho_refs:
            citations.append({"type": "trecho", "index": int(num)})

        # Busca referências a páginas
        page_refs = self.PAGE_PATTERN.findall(answer)
        for p in page_refs:
            citations.append({"type": "page", "value": int(p)})

        # Busca referências a arquivos
        file_refs = self.FILE_PATTERN.findall(answer)
        for f in file_refs:
            citations.append({"type": "file", "value": f.strip()})

        return citations

    def check_grounding(
        self,
        answer: str,
        context_chunks: list[dict],
        question: str
    ) -> GroundingResult:
        """
        Verifica se a resposta está fundamentada no contexto.
        """
        # Extrai conteúdo dos chunks para comparação
        chunk_contents = [c["content"].lower() for c in context_chunks]
        full_context = " ".join(chunk_contents)

        # Normaliza resposta
        answer_lower = answer.lower()

        # 1. Verifica citações explícitas
        citations = self.extract_citations(answer)
        has_citations = len(citations) > 0

        # 2. Verifica se fatos principais aparecem no contexto
        # Extrai frases da resposta (não-greetings)
        answer_sentences = self._extract_factual_sentences(answer_lower)

        supported_sentences = 0
        unsupported_claims = []

        for sentence in answer_sentences:
            # Pula frases muito curtas ou de estilo
            if len(sentence.split()) < 4:
                continue

            # Verifica se a frase tem suporte no contexto
            if self._is_supported_in_context(sentence, full_context):
                supported_sentences += 1
            else:
                unsupported_claims.append(sentence)

        # 3. Calcula confidence score
        total_checks = len(answer_sentences)
        if total_checks == 0:
            confidence = 1.0  # Resposta apenas de estilo/saudação
        else:
            # Pondera: citações explícitas + suporte fático
            citation_bonus = 0.2 if has_citations else 0.0
            factual_support = supported_sentences / max(total_checks, 1)
            confidence = min(1.0, factual_support + citation_bonus)

        # 4. Determina se está fundamentado
        is_grounded = confidence >= self.min_confidence

        # 5. Identifica claims sem suporte
        if unsupported_claims:
            missing_citations = unsupported_claims[:5]  # Top 5
        else:
            missing_citations = []

        return GroundingResult(
            is_grounded=is_grounded,
            answer=answer,
            missing_citations=missing_citations,
            unsupported_claims=unsupported_claims,
            confidence_score=confidence
        )

    def _extract_factual_sentences(self, text: str) -> list[str]:
        """Extrai frases factuais da resposta."""
        # Remove saudação e frases de estilo
        style_patterns = [
            r'^(?:olá|oi|claro|certamente|com certeza|por favor)',
            r'(?:espero que|posso ajudar|estou aqui|qualquer dúvida)',
        ]

        sentences = re.split(r'[.!?]+', text)
        factual = []

        for s in sentences:
            s = s.strip()
            if len(s) < 10:
                continue
            # Pula frases de estilo
            if any(re.search(p, s) for p in style_patterns):
                continue
            factual.append(s)

        return factual

    def _is_supported_in_context(self, sentence: str, context: str) -> bool:
        """
        Verifica se uma frase é suportada pelo contexto.
        Usa sobreposição de tokens-chave.
        """
        # Tokens significativos da frase
        sentence_tokens = self._get_key_tokens(sentence)
        context_tokens = self._get_key_tokens(context)

        if not sentence_tokens:
            return True  # Frase sem tokens factuais

        # Conta sobreposição
        overlap = len(sentence_tokens & context_tokens)
        coverage = overlap / len(sentence_tokens)

        # Threshold de 40% de sobreposição de tokens-chave
        return coverage >= 0.4

    def _get_key_tokens(self, text: str) -> set[str]:
        """Extrai tokens-chave (substantivos, números, entidades)."""
        # Remove stopwords simples
        stopwords = {
            'a', 'o', 'as', 'os', 'um', 'uma', 'uns', 'umas',
            'de', 'do', 'da', 'dos', 'das', 'em', 'no', 'na',
            'nos', 'nas', 'por', 'para', 'com', 'sem', 'sob',
            'sobre', 'entre', 'até', 'após', 'antes', 'durante',
            'é', 'são', 'foi', 'foram', 'ser', 'estar', 'ter',
            'há', 'teve', 'têm', 'tem', 'tinha', 'tinham',
            'que', 'quando', 'onde', 'como', 'porque', 'porquê',
            'se', 'mas', 'ou', 'e', 'nem', 'logo', 'pois',
            'este', 'esta', 'isto', 'esse', 'essa', 'isso',
            'aquele', 'aquela', 'aquilo', 'meu', 'minha', 'seu',
            'sua', 'nosso', 'nossa', 'dele', 'dela', 'deles',
            'delas', 'me', 'te', 'lhe', 'nos', 'vos', 'lhes',
            'mim', 'ti', 'si', 'conosco', 'convosco', 'consigo',
            'alguém', 'ninguém', 'algo', 'nada', 'tudo', 'cada',
            'todo', 'toda', 'todos', 'todas', 'muito', 'muitos',
            'muitas', 'pouco', 'poucos', 'poucas', 'tanto',
        }

        # Extrai palavras (inclui números, datas, valores)
        words = re.findall(r'\b[\w.,/-]+\b', text.lower())

        key_tokens = set()
        for w in words:
            w_clean = w.strip('.,/-')
            if len(w_clean) >= 3 and w_clean not in stopwords:
                key_tokens.add(w_clean)

        return key_tokens


class ResponseEnforcer:
    """
    Pós-processa a resposta do LLM para garantir citações e formato.
    """

    @staticmethod
    def enforce_citation_format(
        answer: str,
        sources: list[dict]
    ) -> str:
        """
        Remove citações técnicas inline (TRECHO X, Fonte: ...) da resposta principal.
        As fontes ficam disponíveis apenas no array 'sources' da API.
        """
        # Remove citações no formato [TRECHO X]
        answer = re.sub(r'\[TRECHO\s+\d+\]', '', answer)
        # Remove citações no formato [Fonte: arquivo.pdf, p. X] (com ou sem espaço após dois-pontos)
        answer = re.sub(r'\[Fonte:\s*[^\]]+\]', '', answer)
        # Remove citações no formato [Documento X]
        answer = re.sub(r'\[Documento\s+\d+\]', '', answer)
        # Remove citações sem colchetes: "Fonte: arquivo.pdf, p. X" ou "Fonte: arquivo.pdf"
        answer = re.sub(r'Fonte:\s*[^\n\.]+(?:\.[^\n\.]*)*', '', answer)
        # Remove linhas que começam com "Fonte:"
        answer = re.sub(r'^Fonte:.*$', '', answer, flags=re.MULTILINE)
        # Remove "Fonte: e ." ou "Fonte: ," padrões residuais
        answer = re.sub(r'Fonte:\s*[e,]\s*\.?', '', answer)

        # Limpa espaços extras e quebras de linha desnecessárias
        answer = re.sub(r'\n{3,}', '\n\n', answer)
        answer = re.sub(r' {2,}', ' ', answer)

        return answer.strip()

    @staticmethod
    def _is_factual_paragraph(text: str) -> bool:
        """Determina se um parágrafo contém informação factual."""
        factual_indicators = [
            r'\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?',  # Números/valores
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # Datas
            r'\b(?:segundo|conforme|de acordo com|conforme consta)\b',
            r'\b(?:valor|total|percentual|porcentagem|quantidade)\b',
            r'\b(?:em|no dia|na data|durante)\b.*\d{4}',
        ]

        text_lower = text.lower()
        return any(re.search(p, text_lower) for p in factual_indicators)

    @staticmethod
    def add_disclaimer_if_needed(answer: str, confidence: float) -> str:
        """Adiciona aviso apenas se confiança for muito baixa (< 0.5)."""
        if confidence < 0.5:
            disclaimer = (
                "\n\n---\n"
                "⚠️ *Nota: Algumas informações podem não estar totalmente confirmadas nos documentos.*"
            )
            return answer + disclaimer
        return answer