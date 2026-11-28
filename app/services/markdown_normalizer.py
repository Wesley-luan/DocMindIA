import re


def normalize_markdown_structure(text: str) -> str:
    """
    Normaliza estrutura markdown para renderização consistente.
    - Garante linha em branco antes/depois de headers (##, ###)
    - Agrupa perguntas distintas sob ### Pergunta X
    - Remove espaçamento excessivo
    """
    if not text:
        return text

    # 1. Normaliza headers de pergunta: "### Pergunta 1" ou "### Pergunta 2" etc
    text = re.sub(r'(^|\n)(###\s+Pergunta\s+\d+.*)', r'\n\n\2\n', text)

    # 2. Normaliza headers de parte: ## a), ## b), ## c) etc
    text = re.sub(r'(^|\n)(##\s+[a-z]\)\s*.+)', r'\n\n\2\n', text)

    # 3. Headers genéricos ## Título / ### Título
    text = re.sub(r'(^|\n)(###\s+.+)', r'\n\n\2\n', text)
    text = re.sub(r'(^|\n)(##\s+.+)', r'\n\n\2\n', text)

    # 4. Remove múltiplas linhas em branco (3+ → 2)
    text = re.sub(r'\n{3,}', '\n\n', text)

    # 5. Remove espaços trailing em linhas
    text = re.sub(r'[ \t]+\n', '\n', text)

    # 6. Garante que não comece/termine com linhas em branco
    return text.strip()