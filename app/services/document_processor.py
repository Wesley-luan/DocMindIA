
import fitz
import io
import pandas as pd
from typing import Union

try:
    import pytesseract
    from pdf2image import convert_from_bytes
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False


def _extract_rotated_page_text(page) -> str:
    """
    Reconstrói o texto de uma página rotacionada
    utilizando as coordenadas das palavras.
    """

    words = page.get_text("words")
    lines = []

    for word in words:
        rect = fitz.Rect(word[:4])
        rect *= page.derotation_matrix

        x = (rect.x0 + rect.x1) / 2
        y = (rect.y0 + rect.y1) / 2

        closest_line = None
        smallest_difference = float("inf")

        for line in lines:
            difference = abs(line["y"] - y)

            if difference <= 4 and difference < smallest_difference:
                closest_line = line
                smallest_difference = difference

        if closest_line is None:
            lines.append({
                "y": y,
                "words": [(x, word[4])]
            })
        else:
            closest_line["words"].append((x, word[4]))

    lines.sort(key=lambda line: line["y"], reverse=True)

    result = []

    for line in lines:
        ordered_words = sorted(
            line["words"],
            key=lambda item: item[0],
            reverse=True
        )

        result.append(
            " ".join(value for _, value in ordered_words)
        )

    return "\n".join(result)


def _extract_text_with_ocr(pdf_content: bytes) -> list[dict]:
    """Extrai texto de PDF usando OCR (para PDFs digitalizados)."""
    if not OCR_AVAILABLE:
        raise ValueError(
            "OCR não disponível. Instale 'pytesseract' e 'pdf2image' para processar PDFs digitalizados."
        )

    try:
        images = convert_from_bytes(pdf_content)
    except Exception as e:
        if "poppler" in str(e).lower() or "PDFInfoNotInstalledError" in str(type(e)):
            raise ValueError(
                "OCR requer poppler instalado. No Windows: baixe poppler de "
                "https://github.com/oschwartz10612/poppler-windows/releases/, "
                "extraia e adicione a pasta 'bin' ao PATH do sistema. "
                "Ou defina POPPLER_PATH no .env"
            )
        raise

    pages = []

    for page_number, image in enumerate(images, start=1):
        text = pytesseract.image_to_string(image, lang='por')
        pages.append({
            "page": page_number,
            "content": text.strip(),
            "characters": len(text.strip())
        })

    return pages


def extract_text_from_pdf(pdf_content: bytes) -> list[dict]:
    """
    Extrai o conteúdo textual de um PDF,
    preservando a ordem de leitura de páginas rotacionadas.
    Tenta extração nativa primeiro; se falhar, usa OCR.
    """

    pages = []

    with fitz.open(stream=pdf_content, filetype="pdf") as pdf:

        for page_number, page in enumerate(pdf, start=1):

            if page.rotation == 90:
                text = _extract_rotated_page_text(page).strip()
            else:
                text = page.get_text("text").strip()

            pages.append({
                "page": page_number,
                "content": text,
                "characters": len(text)
            })

    # Se não extraiu texto de nenhuma página, tenta OCR
    if not any(page["content"] for page in pages):
        print("[PDF] Nenhum texto extraído nativamente, tentando OCR...")
        try:
            pages = _extract_text_with_ocr(pdf_content)
        except ValueError as e:
            raise ValueError(
                "Não foi possível extrair texto do PDF. "
                "O documento pode estar digitalizado como imagem. "
                f"Erro OCR: {str(e)}"
            )

    # Verifica novamente após OCR
    if not any(page["content"] for page in pages):
        raise ValueError(
            "Não foi possível extrair texto do PDF. "
            "O documento pode estar digitalizado como imagem ou OCR falhou."
        )

    return pages


def extract_data_from_excel(file_content: bytes, filename: str) -> list[dict]:
    """
    Extrai dados de arquivos Excel (.xlsx, .xls) ou CSV.
    Retorna lista de páginas (abas/planilhas) com conteúdo estruturado.
    """
    pages = []
    file_ext = filename.lower().split('.')[-1]

    try:
        if file_ext in ('xlsx', 'xls'):
            # Excel - lê todas as abas
            excel_file = pd.ExcelFile(io.BytesIO(file_content))
            for sheet_idx, sheet_name in enumerate(excel_file.sheet_names, start=1):
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                pages.append(_dataframe_to_page(df, sheet_name, sheet_idx))

        elif file_ext == 'csv':
            # CSV - tenta diferentes encodings e separadores
            df = _read_csv_flexible(file_content)
            pages.append(_dataframe_to_page(df, 'Dados', 1))

        else:
            raise ValueError(f"Formato não suportado: {file_ext}")

    except Exception as e:
        raise ValueError(f"Erro ao processar {filename}: {str(e)}")

    if not pages or not any(p["content"] for p in pages):
        raise ValueError("O arquivo não contém dados válidos.")

    return pages


def _read_csv_flexible(file_content: bytes) -> pd.DataFrame:
    """Tenta ler CSV com diferentes configurações."""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    separators = [',', ';', '\t', '|']

    for encoding in encodings:
        for sep in separators:
            try:
                df = pd.read_csv(
                    io.BytesIO(file_content),
                    encoding=encoding,
                    sep=sep,
                    engine='python'
                )
                # Verifica se o CSV foi parseado corretamente (mais de 1 coluna ou dados válidos)
                if len(df.columns) > 1:
                    return df
                elif len(df.columns) == 1 and len(df) > 0:
                    # Verifica se a única coluna parece ser um cabeçalho concatenado
                    col_name = str(df.columns[0])
                    if any(s in col_name for s in separators):
                        continue  # Provavelmente separador errado
                    return df
            except Exception:
                continue

    # Fallback: tenta detectar automaticamente com sep=None
    try:
        return pd.read_csv(io.BytesIO(file_content), encoding='utf-8', sep=None, engine='python')
    except Exception:
        return pd.read_csv(io.BytesIO(file_content), encoding='utf-8', engine='python')


def _dataframe_to_page(df: pd.DataFrame, sheet_name: str, page_num: int) -> dict:
    """Converte DataFrame para formato de página padronizado."""
    # Limpa nomes de colunas
    df.columns = [str(c).strip() for c in df.columns]

    # Remove linhas totalmente vazias
    df = df.dropna(how='all')

    # Remove colunas totalmente vazias
    df = df.dropna(axis=1, how='all')

    # Converte colunas datetime/Timestamp para string para serialização JSON
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]) or df[col].apply(lambda x: isinstance(x, pd.Timestamp)).any():
            df[col] = df[col].astype(str)

    json_data = df.to_dict(orient='records')

    # Estatísticas básicas
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    stats = {}
    for col in numeric_cols:
        stats[col] = {
            "min": float(df[col].min()) if not df[col].isna().all() else None,
            "max": float(df[col].max()) if not df[col].isna().all() else None,
            "mean": float(df[col].mean()) if not df[col].isna().all() else None,
            "sum": float(df[col].sum()) if not df[col].isna().all() else None,
        }

    dtypes = {c: str(t) for c, t in df.dtypes.items()}

    # Conteúdo simplificado pro LLM: resumo + JSON em blocos de código markdown
    summary_lines = [f"Aba: {sheet_name} ({len(df)} linhas, {len(df.columns)} colunas)"]
    summary_lines.append(f"Colunas: {', '.join(df.columns)}")
    if numeric_cols:
        summary_lines.append(f"Colunas numéricas: {', '.join(numeric_cols)}")
        for col in numeric_cols:
            s = stats[col]
            summary_lines.append(f"  {col}: soma={s['sum']:.2f}, média={s['mean']:.2f}, min={s['min']:.2f}, max={s['max']:.2f}")

    content = "\n".join(summary_lines)
    content += "\n\n**Dados:**\n```json\n" + json.dumps(json_data, ensure_ascii=False) + "\n```"
    content += "\n\n**Estatísticas:**\n```json\n" + json.dumps(stats, ensure_ascii=False) + "\n```"
    content += "\n\n**Dtypes:**\n```json\n" + json.dumps(dtypes, ensure_ascii=False) + "\n```"

    return {
        "page": page_num,
        "sheet_name": sheet_name,
        "content": content,
        "characters": len(content),
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": dtypes,
        "json_data": json_data,
        "numeric_columns": numeric_cols,
        "stats": stats
    }


import json
