
import re


def extract_technical_evidence(
    content: str,
    filename: str,
    page: int | str
) -> list[str]:
    """
    Extrai relações técnicas demonstradas pelo código original.
    Não utiliza inferência de modelos de linguagem.
    """

    evidence = []

    imports_by_module = extract_imports(content)
    modules_to_analyze = imports_by_module.copy()

    if filename not in modules_to_analyze:
        modules_to_analyze[filename] = set()
    if not imports_by_module:
        imports_by_module[filename] = set()

        for line in content.splitlines():
            from_match = re.match(
                r"^\s*from\s+([\w.]+)\s+import\b",
                line
            )

            import_match = re.match(
                r"^\s*import\s+([\w., ]+)",
                line
            )

            if from_match:
                library = from_match.group(1).split(".")[0]
                imports_by_module[filename].add(library)

            elif import_match:
                libraries = import_match.group(1).split(",")

                for library in libraries:
                    library = library.strip().split(" as ")[0]
                    imports_by_module[filename].add(
                        library.split(".")[0]
                    )

    for module, libraries in imports_by_module.items():

        for library in sorted(libraries):
            if library in {"sqlalchemy", "pymysql", "dotenv", "os"}:
                continue

            if library == "pandas":
                evidence.append(
                    f"Pandas: import identificado no módulo {module}; "
                    "responsabilidade: manipulação e análise de dados."
                )



            else:
                evidence.append(
                    f"Biblioteca identificada: {library}; "
                    f"módulo de origem: {module}."
                )
    # Identifica o arquivo Python presente no conteúdo do documento.
    module_match = re.search(
        r"(?m)^\s*((?:[\w.-]+/)+[\w.-]+\.py)\s*$",
        content
    )

    source_module = (
        module_match.group(1)
        if module_match
        else filename
    )


    # 1. Identifica imports Python
    imports = re.findall(
        r"(?m)^\s*(?:from\s+([\w.]+)\s+import\s+([\w*, ]+)"
        r"|import\s+([\w., ]+))",
        content
    )

    imported_modules = set()
    imported_names = set()

    for module, names, direct_imports in imports:
        if module:
            imported_modules.add(module.split(".")[0])

            for name in names.split(","):
                imported_names.add(name.strip().split(" as ")[0])

        if direct_imports:
            for name in direct_imports.split(","):
                imported_modules.add(name.strip().split(" as ")[0].split(".")[0])

    # 2. Identifica criação de Engine com SQLAlchemy
    for module, libraries in imports_by_module.items():

        if "sqlalchemy" not in libraries:
            continue

        if module == filename and not extract_imports(content):
            module_content = content
        else:
            module_start = content.find(module)

            if module_start == -1:
                continue

            module_content = content[module_start + len(module):]

            next_module = re.search(
                r"(?m)^\s*(?:[\w.-]+/)+[\w.-]+\.py\s*$",
                module_content
            )

            if next_module:
                module_content = module_content[:next_module.start()]

        sqlalchemy_import = re.search(
            r"(?m)^\s*from\s+sqlalchemy\s+import\s+.*\bcreate_engine\b",
            module_content
        )

        engine_call = re.search(
            r"\bcreate_engine\s*\(",
            module_content
        )

        if sqlalchemy_import and engine_call:
            evidence.append(
                f"SQLAlchemy: módulo de origem: {module}; "
                "chamada identificada: create_engine(...); "
                "responsabilidade comprovada: criar um objeto Engine do SQLAlchemy "
                "para gerenciar conexões com o banco de dados. "
                "Esta evidência não comprova utilização de ORM ou operações CRUD."
            )

    # 3. Identifica driver na string de conexão por módulo
    for module, libraries in imports_by_module.items():

        if module == filename and not extract_imports(content):
            module_content = content
        else:
            module_start = content.find(module)

            if module_start == -1:
                continue

            module_content = content[module_start + len(module):]

            next_module = re.search(
                r"(?m)^\s*(?:[\w.-]+/)+[\w.-]+\.py\s*$",
                module_content
            )

            if next_module:
                module_content = module_content[:next_module.start()]

        connection_urls = re.findall(
            r"""['"]([a-zA-Z][\w+.-]*)://""",
            module_content
        )

        for url_scheme in connection_urls:
            parts = url_scheme.split("+")

            dialect = parts[0].lower()
            driver = parts[1].lower() if len(parts) > 1 else None

            if dialect == "mysql":
                evidence.append(
                    f"Banco de dados: módulo de origem: {module}; "
                    "a string de conexão utiliza MySQL."
                )

            if dialect == "mysql" and driver == "pymysql":
                evidence.append(
                    f"PyMySQL: módulo de origem: {module}; "
                    "driver identificado na URL mysql+pymysql://; "
                    "responsabilidade: atuar como driver de comunicação "
                    "entre a aplicação e o banco de dados MySQL."
                )

    # 4. Identifica carregamento de variáveis de ambiente
    for module, libraries in imports_by_module.items():

        if "dotenv" not in libraries:
            continue

        if module == filename and not extract_imports(content):
            module_content = content
        else:
            module_start = content.find(module)

            if module_start == -1:
                continue

            module_content = content[module_start + len(module):]

            next_module = re.search(
                r"(?m)^\s*(?:[\w.-]+/)+[\w.-]+\.py\s*$",
                module_content
            )

            if next_module:
                module_content = module_content[:next_module.start()]

        dotenv_import = re.search(
            r"(?m)^\s*from\s+dotenv\s+import\s+.*\bload_dotenv\b",
            module_content
        )

        dotenv_call = re.search(
            r"\bload_dotenv\s*\(",
            module_content
        )

        if dotenv_import and dotenv_call:
            evidence.append(
                f"python-dotenv: módulo de origem: {module}; "
                "import identificado: load_dotenv; "
                "chamada identificada: load_dotenv(); "
                "responsabilidade: localizar e carregar variáveis do arquivo .env "
                "para o ambiente do processo Python."
            )

    environment_variables_by_module = {}
    print("DEBUG modules:", modules_to_analyze)
    print("DEBUG content:", content)
    for module in modules_to_analyze:

        if module == filename and not extract_imports(content):
            module_content = content
        else:
            module_start = content.find(module)

            if module_start == -1:
                continue

            module_content = content[module_start + len(module):]

            next_module = re.search(
                r"(?m)^\s*(?:[\w.-]+/)+[\w.-]+\.py\s*$",
                module_content
            )

            if next_module:
                module_content = module_content[:next_module.start()]

        variables = sorted(set(re.findall(
            r"""os\.getenv\s*\(\s*['"]([A-Z][A-Z0-9_]*)['"]""",
            module_content
        )))
        print("DEBUG module:", module)
        print("DEBUG variables:", variables)
        if variables:
            environment_variables_by_module[module] = variables

    for module, variables in environment_variables_by_module.items():
        evidence.append(
            f"Variáveis de ambiente: módulo de origem: {module}; "
            "o código utiliza os.getenv() para consultar: "
            + ", ".join(variables)
            + "."
        )


    if not evidence:
        return []

    # 6. Associa as evidências à origem
    return [
        f"[Arquivo: {filename} | Página: {page}] {item}"
        for item in evidence
    ]
def extract_imports(content: str) -> dict[str, set[str]]:
    """
    Identifica bibliotecas e módulos associados aos imports Python.
    """

    imports_by_module = {}
    current_module = None

    for line in content.splitlines():

        module_match = re.match(
            r"^\s*((?:[\w.-]+/)+[\w.-]+\.py)\s*$",
            line
        )

        if module_match:
            current_module = module_match.group(1)
            imports_by_module.setdefault(current_module, set())
            continue

        if not current_module:
            continue

        from_match = re.match(
            r"^\s*from\s+([\w.]+)\s+import\b",
            line
        )

        import_match = re.match(
            r"^\s*import\s+([\w., ]+)",
            line
        )

        if from_match:
            library = from_match.group(1).split(".")[0]
            imports_by_module[current_module].add(library)

        elif import_match:
            libraries = import_match.group(1).split(",")

            for library in libraries:
                library = library.strip().split(" as ")[0]
                imports_by_module[current_module].add(
                    library.split(".")[0]
                )

    return imports_by_module