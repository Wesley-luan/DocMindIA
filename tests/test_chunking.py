
import pytest

from app.services.chucking_service import split_text_into_chunks


def test_split_text_into_chunks():

    pages = [
        {
            "page": 1,
            "content": "A" * 2500
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=1000,
        chunk_overlap=200
    )

    assert len(chunks) == 3

    assert chunks[0]["metadata"]["page"] == 1

    assert len(chunks[0]["content"]) == 1000


def test_invalid_chunk_size():

    with pytest.raises(ValueError):

        split_text_into_chunks(
            [],
            chunk_size=0
        )


def test_invalid_overlap():

    with pytest.raises(ValueError):

        split_text_into_chunks(
            [],
            chunk_size=1000,
            chunk_overlap=1000
        )


def test_split_text_preserves_complete_lines():

    pages = [
        {
            "page": 1,
            "content": "linha um\nlinha dois\nlinha tres\n"
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=15,
        chunk_overlap=3
    )

    original_lines = {
        "linha um",
        "linha dois",
        "linha tres"
    }

    for chunk in chunks:
        chunk_lines = chunk["content"].splitlines()

        for line in chunk_lines:
            assert line in original_lines



def test_split_text_preserves_file_paths():

    pages = [
        {
            "page": 1,
            "content": (
                "Código-fonte completo\n"
                "src/db/database.py\n"
                "from sqlalchemy import create_engine\n"
                "engine = create_engine(connection_string)\n"
            )
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=60,
        chunk_overlap=10
    )

    all_content = "\n".join(
        chunk["content"] for chunk in chunks
    )

    assert "src/db/database.py" in all_content
    assert "from sqlalchemy import create_engine" in all_content



def test_split_text_preserves_overlap():

    pages = [
        {
            "page": 1,
            "content": "ABCDEFGHIJ\nKLMNOPQRST\nUVWXYZ"
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=25,
        chunk_overlap=5
    )

    assert len(chunks) >= 2

    assert (
        set(chunks[0]["content"])
        & set(chunks[1]["content"])
    )

def test_split_text_preserves_source_indexes():

    original_text = (
        "Introdução ao projeto\n"
        "Arquitetura utilizando FastAPI\n"
        "Banco de dados com PostgreSQL\n"
        "Integração com modelos de IA\n"
    )

    pages = [
        {
            "page": 1,
            "content": original_text
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=45,
        chunk_overlap=10
    )

    for chunk in chunks:
        metadata = chunk["metadata"]

        start = metadata["start_index"]
        end = metadata["end_index"]

        # Os índices devem estar dentro do texto original.
        assert 0 <= start < end <= len(original_text)

        # O conteúdo deve corresponder ao intervalo original.
        assert chunk["content"] == original_text[start:end].strip()

        # A página de origem deve ser preservada.
        assert metadata["page"] == 1

def test_split_text_preserves_table_header_with_rows():

    pages = [
        {
            "page": 1,
            "content": (
                "Relatório de remunerações\n"
                "Competência | Valor\n"
                "01/2025 | 1500,00\n"
                "02/2025 | 1800,00\n"
                "03/2025 | 2100,00\n"
                "04/2025 | 1900,00\n"
            )
        }
    ]

    chunks = split_text_into_chunks(
        pages,
        chunk_size=65,
        chunk_overlap=20
    )

    assert chunks

    for chunk in chunks:
        if "01/2025" in chunk["content"]:
            assert "Competência | Valor" in chunk["content"]