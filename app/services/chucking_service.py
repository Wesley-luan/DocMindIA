
def split_text_into_chunks(
    pages: list[dict],
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[dict]:

    if chunk_size <= 0:
        raise ValueError("chunk_size deve ser maior que zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap deve ser positivo e menor que chunk_size."
        )

    chunks = []

    for page in pages:
        text = page["content"]
        page_number = page["page"]
        sheet_name = page.get("sheet_name", page.get("page", "Dados"))
        file_type = page.get("file_type", "pdf")

        if not text:
            continue

        # Excel/CSV: não divide em chunks - mantém cada aba como um chunk único
        # para preservar a estrutura de dados (JSON, estatísticas, dtypes)
        if file_type in ('excel', 'csv'):
            chunks.append({
                "content": text,
                "metadata": {
                    "page": page_number,
                    "sheet_name": sheet_name,
                    "start_index": 0,
                    "end_index": len(text)
                }
            })
            continue

        # PDF: lógica original de chunking
        # Identifica cabeçalhos de blocos tabulares.
        lines = []
        position = 0

        for line in text.splitlines(keepends=True):
            content = line.rstrip("\r\n")

            lines.append({
                "content": content,
                "start": position,
                "end": position + len(line)
            })

            position += len(line)

        table_headers = []

        index = 0

        while index < len(lines):
            if lines[index]["content"].count("|") < 1:
                index += 1
                continue

            block_start = index

            while (
                index < len(lines)
                and lines[index]["content"].count("|") >= 1
            ):
                index += 1

            if index - block_start >= 2:
                table_headers.append({
                    "start": lines[block_start]["start"],
                    "end": lines[index - 1]["end"],
                    "header": lines[block_start]["content"]
                })

        start = 0

        while start < len(text):

            target_end = min(
                start + chunk_size,
                len(text)
            )

            end = target_end

            if target_end < len(text):
                newline_position = text.rfind(
                    "\n",
                    start,
                    target_end
                )

                if newline_position > start:
                    end = newline_position + 1

            chunk_content = text[start:end].strip()

            if chunk_content:

                # Verifica se o intervalo contém linhas de uma tabela.
                for table in table_headers:

                    overlaps_table = (
                        end > table["start"]
                        and start < table["end"]
                    )

                    header_present = (
                        table["header"] in chunk_content
                    )

                    if overlaps_table and not header_present:
                        chunk_content = (
                            table["header"] + "\n" + chunk_content
                        )

                chunks.append({
                    "content": chunk_content,
                    "metadata": {
                        "page": page_number,
                        "sheet_name": sheet_name,
                        "start_index": start,
                        "end_index": end
                    }
                })

            if end >= len(text):
                break

            desired_start = max(
                start + 1,
                end - chunk_overlap
            )

            previous_newline = text.rfind(
                "\n",
                start,
                desired_start
            )

            if previous_newline >= start:
                next_start = previous_newline + 1
            else:
                next_newline = text.find(
                    "\n",
                    desired_start,
                    end
                )

                if next_newline != -1:
                    next_start = next_newline + 1
                else:
                    next_start = desired_start

            if next_start <= start:
                next_start = desired_start

            start = next_start

    return chunks
