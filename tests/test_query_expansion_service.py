
import pytest

from unittest.mock import AsyncMock

from app.services.query_expansion_service import QueryExpansionService


@pytest.mark.asyncio
async def test_generate_queries_returns_complementary_queries():

    llm = AsyncMock()

    llm.generate.return_value = (
        "Quais são os valores individuais registrados?\n"
        "Qual é o valor consolidado?\n"
        "Quais são os valores individuais registrados?"
    )

    service = QueryExpansionService(llm)

    queries = await service.generate_queries(
        "Como os valores individuais se relacionam com o consolidado?"
    )

    assert len(queries) == 2
    assert queries[0] == "Quais são os valores individuais registrados?"
    assert queries[1] == "Qual é o valor consolidado?"

    llm.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_generate_queries_ignores_original_question():

    llm = AsyncMock()

    question = "Qual é o total de remunerações?"

    llm.generate.return_value = (
        f"{question}\n"
        "Como os valores mensais foram registrados?"
    )

    service = QueryExpansionService(llm)

    queries = await service.generate_queries(question)

    assert len(queries) == 1
    assert queries[0] == "Como os valores mensais foram registrados?"


@pytest.mark.asyncio
async def test_generate_queries_limits_results_to_three():

    llm = AsyncMock()

    llm.generate.return_value = (
        "Consulta alternativa 1\n"
        "Consulta alternativa 2\n"
        "Consulta alternativa 3\n"
        "Consulta alternativa 4"
    )

    service = QueryExpansionService(llm)

    queries = await service.generate_queries("Pergunta original")

    assert len(queries) == 3


@pytest.mark.asyncio
async def test_generate_queries_handles_empty_response():

    llm = AsyncMock()
    llm.generate.return_value = ""

    service = QueryExpansionService(llm)

    queries = await service.generate_queries("Pergunta original")

    assert queries == []
