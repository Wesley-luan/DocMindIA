
from app.services.technical_evidence import extract_technical_evidence
from app.services.technical_evidence import extract_imports

def test_extracts_sqlalchemy_engine():
    content = """
from sqlalchemy import create_engine

engine = create_engine(connection_string)
"""

    evidence = extract_technical_evidence(
        content, "database.py", 10
    )

    assert any("SQLAlchemy" in item for item in evidence)
    assert any("create_engine" in item for item in evidence)

def test_extracts_pymysql_driver_from_multiple_modules():
    content = """
main.py
from src.db.database import get_db_engine

src/db/database.py
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def get_db_engine():
    connection_string = "mysql+pymysql://user:password@host/database"
    engine = create_engine(connection_string)
    return engine

src/db/quests.py
import pandas as pd
"""

    evidence = extract_technical_evidence(
        content, "Relatorio_Tecnico_Desafio_Looqbox.pdf", 10
    )

    assert any("PyMySQL" in item for item in evidence)
    assert any("src/db/database.py" in item for item in evidence)


def test_extracts_pymysql_driver():
    content = """
connection_string = "mysql+pymysql://user:password@host/database"
"""

    evidence = extract_technical_evidence(
        content, "database.py", 10
    )

    assert any("PyMySQL" in item for item in evidence)


def test_extracts_python_dotenv():
    content = """
from dotenv import load_dotenv

load_dotenv()
"""

    evidence = extract_technical_evidence(
        content, "database.py", 10
    )

    assert any("python-dotenv" in item for item in evidence)
    assert any("load_dotenv" in item for item in evidence)


def test_extracts_environment_variables():
    content = """
import os

DB_HOST = os.getenv("TT_DB_HOST")
DB_USER = os.getenv("TT_DB_USER")
"""

    evidence = extract_technical_evidence(
        content, "database.py", 10
    )

    assert any("TT_DB_HOST" in item for item in evidence)
    assert any("TT_DB_USER" in item for item in evidence)


def test_returns_empty_when_no_technical_evidence():
    content = """
def calculate_total(a, b):
    return a + b
"""

    evidence = extract_technical_evidence(
        content, "utils.py", 2
    )

    assert evidence == []


def test_sqlalchemy_evidence_describes_engine_responsibility():
    content = """
from sqlalchemy import create_engine
engine = create_engine(connection_string)
"""

    evidence = extract_technical_evidence(content, "database.py", 10)

    sqlalchemy_evidence = next(
        item for item in evidence if "SQLAlchemy" in item
    )

    assert "Engine" in sqlalchemy_evidence
    assert "create_engine" in sqlalchemy_evidence
    assert "ORM" in sqlalchemy_evidence


def test_dotenv_evidence_describes_environment_loading():
    content = """
from dotenv import load_dotenv
load_dotenv()
"""

    evidence = extract_technical_evidence(content, "database.py", 10)

    dotenv_evidence = next(
        item for item in evidence if "python-dotenv" in item
    )

    assert "load_dotenv()" in dotenv_evidence
    assert ".env" in dotenv_evidence
    assert "ambiente do processo Python" in dotenv_evidence


def test_identifies_pandas_in_quests_module():
    content = """
src/db/quests.py

import pandas as pd

def process_data():
    return pd.DataFrame()
"""

    evidence = extract_technical_evidence(
        content,
        "Relatorio_Tecnico.pdf",
        10
    )

    pandas_evidence = next(
        item for item in evidence if "Pandas" in item
    )

    assert "src/db/quests.py" in pandas_evidence
    assert "manipulação" in pandas_evidence.lower()


def test_does_not_classify_pandas_as_database_connection():
    content = """
src/db/quests.py

import pandas as pd

def process_data():
    return pd.DataFrame()
"""

    evidence = extract_technical_evidence(
        content,
        "Relatorio_Tecnico.pdf",
        10
    )

    pandas_evidence = next(
        item for item in evidence if "Pandas" in item
    )

    assert "conexão com o banco" not in pandas_evidence.lower()
    assert "driver" not in pandas_evidence.lower()

def test_extract_imports_by_source_module():

    content = """
src/db/database.py

from dotenv import load_dotenv
from sqlalchemy import create_engine

src/db/quests.py

import pandas as pd
import numpy as np
"""

    imports = extract_imports(content)

    assert imports["src/db/database.py"] == {
        "dotenv",
        "sqlalchemy"
    }

    assert imports["src/db/quests.py"] == {
        "pandas",
        "numpy"
    }


def test_does_not_associate_sqlalchemy_with_wrong_module():
    content = """
src/db/other.py

from sqlalchemy import create_engine

src/db/database.py

def get_db_engine():
    engine = create_engine("mysql+pymysql://user:pass@host/db")
    return engine
"""
    evidence = extract_technical_evidence(
        content,
        "Relatorio_Tecnico.pdf",
        10
    )

    sqlalchemy_evidence = [
        item for item in evidence
        if "SQLAlchemy:" in item
    ]

    assert sqlalchemy_evidence == []