
import fitz
import json
import re


from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from app.api.auth import get_current_user
from app.services.document_processor import extract_text_from_pdf, extract_data_from_excel
from app.services.document_service import DocumentService, get_embedding_collection_name
from app.database.vector_store import VectorStore
from app.core.config import settings
import hashlib
from typing import List, Optional

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


ALLOWED_EXTENSIONS = {'.pdf', '.xlsx', '.xls', '.csv'}

DOCUMENT_CATEGORIES = [
    "holerite",
    "contrato",
    "extrato_bancario",
    "nota_fiscal",
    "relatorio",
    "outro"
]

def get_file_type(filename: str) -> str:
    """Retorna o tipo do arquivo baseado na extensão."""
    ext = filename.lower().split('.')[-1]
    if ext == 'pdf':
        return 'pdf'
    elif ext in ('xlsx', 'xls'):
        return 'excel'
    elif ext == 'csv':
        return 'csv'
    return 'unknown'


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    category: str = Form(default="outro")
):

    if category not in DOCUMENT_CATEGORIES:
        category = "outro"

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Nome do arquivo não fornecido."
        )

    file_ext = '.' + file.filename.lower().split('.')[-1]
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato não suportado. Permitidos: PDF, Excel (.xlsx, .xls), CSV."
        )

    content = await file.read()

    file_hash = hashlib.sha256(content).hexdigest()

    document_service = DocumentService()

    existing_document = document_service.find_document(
        user_id=user["id"],
        file_hash=file_hash
    )

    if existing_document:
        return {
            "document_id": existing_document["document_id"],
            "filename": existing_document["filename"],
            "status": "already_exists",
            "category": existing_document.get("category", "outro"),
            "user_id": user["id"]
        }

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="O arquivo ultrapassa o limite de 10 MB."
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="O arquivo está vazio."
        )

    file_type = get_file_type(file.filename)

    try:
        # 1. Extração baseada no tipo
        if file_type == 'pdf':
            pages = extract_text_from_pdf(content)
        elif file_type in ('excel', 'csv'):
            pages = extract_data_from_excel(content, file.filename)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de arquivo não suportado: {file_type}"
            )

    except (ValueError, fitz.FileDataError) as e:
        raise HTTPException(
            status_code=422,
            detail=f"Não foi possível processar o arquivo: {str(e)}"
        )

    # 2. Estatísticas do documento
    total_characters = sum(
        page.get("characters", 0) for page in pages
    )
    total_rows = sum(
        page.get("rows", 0) for page in pages
    )

    document_to_replace = document_service.find_document(
        user_id=user["id"],
        filename=file.filename
    )
    # 3. Geração de embeddings e armazenamento vetorial
    try:
        document_service = DocumentService()

        result = await document_service.ingest_document(
            pages=pages,
            filename=file.filename,
            document_id=(
                document_to_replace["document_id"]
                if document_to_replace else None
            ),
            file_hash=file_hash,
            user_id=user["id"],
            file_type=file_type
        )

        # Store category metadata
        vector_store = VectorStore()
        collection_name = get_embedding_collection_name()
        collection = vector_store.get_or_create_collection(collection_name)

        # Update metadata with category
        for chunk_id in [f"{result['document_id']}_{i}" for i in range(result['chunks_count'])]:
            try:
                collection.update(
                    ids=[chunk_id],
                    metadatas=[{"category": category}]
                )
            except Exception:
                pass  # Ignore if chunk not found

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    return {
        "document_id": result["document_id"],
        "filename": file.filename,
        "file_type": file_type,
        "category": category,
        "status": "indexed",
        "total_pages": len(pages),
        "total_rows": total_rows,
        "total_characters": total_characters,
        "chunks_count": result["chunks_count"],
        "collection_name": result["collection_name"],
        "embedding_provider": result["embedding_provider"],
        "embedding_model": result["embedding_model"],
        "user_id": user["id"]
    }

@router.get("")
async def list_documents(
    user: dict = Depends(get_current_user)
):
    document_service = DocumentService()

    documents = document_service.list_documents(user_id=user["id"])

    # Add category to each document by checking metadata
    for doc in documents:
        if "category" not in doc:
            doc["category"] = "outro"

    return {
        "documents": documents,
        "total": len(documents),
        "user_id": user["id"]
    }


@router.get("/{document_id}/analytics")
async def get_document_analytics(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    """Retorna dados estruturados para analytics de planilhas (Excel/CSV)."""
    document_service = DocumentService()
    vector_store = VectorStore()

    # Verifica se o documento pertence ao usuário
    documents = document_service.list_documents(user_id=user["id"])
    doc = next((d for d in documents if d["document_id"] == document_id), None)

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Documento não encontrado."
        )

    # Busca todos os chunks do documento
    collection_name = get_embedding_collection_name()
    collection = vector_store.get_or_create_collection(collection_name)

    results = collection.get(
        where={
            "$and": [
                {"document_id": document_id},
                {"user_id": user["id"]}
            ]
        },
        include=["documents", "metadatas"]
    )

    if not results["ids"]:
        raise HTTPException(
            status_code=404,
            detail="Nenhum dado encontrado para este documento."
        )

    # Reconstrói as abas/planilhas a partir dos chunks
    sheets_map = {}

    for document_content, metadata in zip(results["documents"], results["metadatas"]):
        sheet_name = metadata.get("sheet_name", metadata.get("page", "Dados"))
        page_num = metadata.get("page", 1)

        if sheet_name not in sheets_map:
            sheets_map[sheet_name] = {
                "sheet_name": sheet_name,
                "page": page_num,
                "content": "",
                "rows": 0,
                "columns": [],
                "dtypes": {},
                "json_data": [],
                "numeric_columns": [],
                "stats": {}
            }

        sheet = sheets_map[sheet_name]
        sheet["content"] += document_content + "\n\n"

        # Tenta extrair json_data do conteúdo (formato markdown com bloco de código JSON)
        json_match = re.search(r'```json\n(.*?)\n```', document_content, re.DOTALL)
        if json_match:
            try:
                json_data = json.loads(json_match.group(1))
                # Handle both array and single object
                if isinstance(json_data, dict):
                    json_data = [json_data]
                if json_data and not sheet["json_data"]:
                    sheet["json_data"] = json_data
                    if json_data and isinstance(json_data[0], dict):
                        sheet["columns"] = list(json_data[0].keys())
                        sheet["rows"] = len(json_data)
            except json.JSONDecodeError:
                pass

        # Tenta extrair stats do conteúdo
        stats_match = re.search(r'\*\*Estatísticas:\*\*\n```json\n(.*?)\n```', document_content, re.DOTALL)
        if stats_match:
            try:
                stats = json.loads(stats_match.group(1))
                if stats and not sheet["stats"]:
                    sheet["stats"] = stats
                    sheet["numeric_columns"] = list(stats.keys())
            except json.JSONDecodeError:
                pass

        # Tenta extrair dtypes
        dtypes_match = re.search(r'\*\*Dtypes:\*\*\n```json\n(.*?)\n```', document_content, re.DOTALL)
        if dtypes_match:
            try:
                dtypes = json.loads(dtypes_match.group(1))
                if dtypes and not sheet["dtypes"]:
                    sheet["dtypes"] = dtypes
            except json.JSONDecodeError:
                pass

    sheets = list(sheets_map.values())

    # Se não conseguiu extrair dados estruturados, tenta usar o conteúdo bruto
    for sheet in sheets:
        if not sheet["json_data"] and sheet["content"]:
            # Tenta extrair do markdown table
            lines = sheet["content"].split('\n')
            table_lines = [l for l in lines if l.strip().startswith('|')]
            if len(table_lines) >= 2:
                # Parse markdown table header
                header_line = table_lines[0]
                columns = [c.strip() for c in header_line.split('|')[1:-1]]
                sheet["columns"] = columns

                # Parse data rows
                json_data = []
                for line in table_lines[2:]:  # Skip header and separator
                    cells = [c.strip() for c in line.split('|')[1:-1]]
                    if len(cells) == len(columns):
                        row = {}
                        for i, col in enumerate(columns):
                            val = cells[i]
                            # Try to convert to number
                            try:
                                if '.' in val:
                                    row[col] = float(val)
                                else:
                                    row[col] = int(val)
                            except ValueError:
                                row[col] = val
                        json_data.append(row)
                sheet["json_data"] = json_data
                sheet["rows"] = len(json_data)

    # Filter out sheets with no data (e.g., PDFs without tables)
    sheets = [s for s in sheets if s["json_data"] and len(s["json_data"]) > 0]

    return {
        "document_id": document_id,
        "filename": doc["filename"],
        "sheets": sheets
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    document_service = DocumentService()

    deleted_count = document_service.delete_document(
        document_id=document_id,
        user_id=user["id"]
    )

    if deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Documento não encontrado."
        )

    return {
        "document_id": document_id,
        "deleted_chunks": deleted_count,
        "status": "deleted"
    }
