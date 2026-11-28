
import asyncio
import json
from pathlib import Path

from app.services.document_processor import extract_text_from_pdf
from app.services.document_service import DocumentService


BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = BASE_DIR / "evaluation" / "datasets" / "looqbox.json"

COLLECTION_NAME = "docmind_evaluation"

DOCUMENT_ID = "looqbox-evaluation"

TOP_K = 5


async def main():
    with open(DATASET_PATH, encoding="utf-8") as file:
        dataset = json.load(file)

    pdf_path = BASE_DIR / "data" / dataset["document"]
    pdf_content = pdf_path.read_bytes()

    pages = extract_text_from_pdf(pdf_content)

    document_service = DocumentService(
        collection_name=COLLECTION_NAME
    )

    ingestion = await document_service.ingest_document(
        pages=pages,
        filename=dataset["document"],
        document_id=DOCUMENT_ID
    )

    print("\nDOCUMENTO INDEXADO")
    print(f"Coleção: {ingestion['collection_name']}")
    print(f"Chunks: {ingestion['chunks_count']}")

    hits = 0

    print("\nRESULTADOS DA RECUPERAÇÃO\n")

    for question in dataset["questions"]:
        results = await document_service.search_documents(
            query=question["question"],
            top_k=TOP_K,
            document_id=DOCUMENT_ID
        )

        expected_pages = set(question["expected_pages"])

        retrieved_pages = {
            int(result["metadata"]["page"])
            for result in results
        }

        matched_pages = expected_pages & retrieved_pages

        if matched_pages:
            hits += 1

        print(f"Pergunta: {question['id']}")
        print(f"Esperadas: {sorted(expected_pages)}")
        print(f"Recuperadas: {sorted(retrieved_pages)}")
        print(f"Encontradas: {sorted(matched_pages)}")
        print(f"Resultado: {'HIT' if matched_pages else 'MISS'}")
        print("-" * 50)

    total = len(dataset["questions"])
    hit_rate = (hits / total) * 100 if total else 0

    print("\nRESUMO DA AVALIAÇÃO")
    print(f"Perguntas: {total}")
    print(f"Hits: {hits}")
    print(f"Misses: {total - hits}")
    print(f"Hit Rate: {hit_rate:.2f}%")


if __name__ == "__main__":
    asyncio.run(main())
