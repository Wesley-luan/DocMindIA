import re
from app.services.technical_evidence import extract_technical_evidence


def build_context(chunks: list[dict]) -> list[str]:
    """
    Organiza os trechos recuperados para envio ao LLM,
    preservando o conteúdo original e sua localização.
    """

    context = []

    for index, chunk in enumerate(chunks, start=1):
        metadata = chunk["metadata"]

        filename = metadata.get("filename", "Documento")
        page = metadata.get("page", "Não informada")
        content = chunk["content"]

        formatted_chunk = (
            f"[TRECHO {index}]\n"
            f"Arquivo: {filename}\n"
            f"Página: {page}\n\n"
            f"CONTEÚDO:\n"
            f"{content}"
        )

        context.append(formatted_chunk)

    return context