
from app.ai.providers.base import LLMProvider


class QueryExpansionService:

    def __init__(self, llm: LLMProvider):
        self.llm = llm

    async def generate_queries(self, question: str) -> list[str]:
        system_prompt = """
Você é um componente de expansão de consultas para um sistema RAG.

Sua tarefa é gerar até 3 consultas alternativas que ajudem a recuperar
evidências necessárias para responder à pergunta original.

Regras:
- Preserve o significado da pergunta.
- Identifique diferentes informações necessárias para respondê-la.
- Não invente fatos, entidades, datas ou valores.
- Não responda à pergunta.
- Não presuma o tipo de documento.
- Gere consultas em português.
- Retorne somente uma consulta por linha.
- Não use numeração, marcadores ou explicações.
"""

        user_prompt = f"""
Pergunta original:
{question}

Gere consultas complementares para recuperar as evidências necessárias.
"""

        response = await self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            context=[]
        )

        response_text = response.content if hasattr(response, 'content') else str(response)

        queries = [
            line.strip().lstrip("-•0123456789. ")
            for line in response_text.splitlines()
            if line.strip()
        ]

        unique_queries = []
        seen = {question.strip().lower()}

        for query in queries:
            normalized = query.lower()

            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_queries.append(query)

        return unique_queries[:3]
