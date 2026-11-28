
from app.services.context_builder import build_context


def test_context_includes_original_content_and_metadata():
    chunks = [
        {
            "content": "O contrato estabelece prazo de vigência de 12 meses.",
            "metadata": {
                "filename": "contrato.pdf",
                "page": 3
            }
        }
    ]

    context = build_context(chunks)

    assert len(context) == 1

    result = context[0]

    assert "CONTEÚDO" in result
    assert "O contrato estabelece prazo de vigência de 12 meses." in result
    assert "contrato.pdf" in result
    assert "Página: 3" in result


def test_context_supports_multiple_documents_and_pages():
    chunks = [
        {
            "content": "Receita anual de R$ 500.000.",
            "metadata": {
                "filename": "relatorio.pdf",
                "page": 2
            }
        },
        {
            "content": "O produto deve ser armazenado entre 2°C e 8°C.",
            "metadata": {
                "filename": "manual.pdf",
                "page": 5
            }
        }
    ]

    context = build_context(chunks)

    assert len(context) == 2
    assert "relatorio.pdf" in context[0]
    assert "Página: 2" in context[0]
    assert "manual.pdf" in context[1]
    assert "Página: 5" in context[1]