"""Configuração do pytest.

Cada teste começa com o banco recriado do zero: o conftest lê db/reset.sql
para saber quais arquivos rodar e em que ordem, e os executa com psycopg.
Assim os testes não dependem do programa psql (útil para quem roda o banco
pelo Docker).

O 05_seed_demo.sql fica de fora de propósito: ele é dados extras para a
demonstração da app e não deve entrar nos testes.

ATENÇÃO: apaga o esquema public do banco de DATABASE_URL. Por segurança,
só roda contra banco local (localhost/127.0.0.1 ou o nome 'banco' do
Docker Compose).
"""

import re
import sys
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

# A raiz do repositório precisa estar no caminho para "import comum" funcionar.
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from comum import db  # noqa: E402

PASTA_DB = RAIZ / "db"
HOSTS_LOCAIS = {"", "localhost", "127.0.0.1", "::1", "banco"}
IGNORADOS = {"05_seed_demo.sql"}


def scripts_do_reset() -> list[Path]:
    """Os arquivos incluídos pelo reset.sql (linhas '\\ir arquivo.sql'),
    menos os que não entram nos testes."""
    texto = (PASTA_DB / "reset.sql").read_text(encoding="utf-8")
    return [
        PASTA_DB / nome
        for nome in re.findall(r"^\\ir\s+(\S+)", texto, re.M)
        if nome not in IGNORADOS
    ]


def recriar_banco() -> None:
    with psycopg.connect(db.url_do_banco(), autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        for script in scripts_do_reset():
            conn.execute(script.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def banco_novo():
    host = conninfo_to_dict(db.url_do_banco()).get("host", "")
    if host not in HOSTS_LOCAIS:
        pytest.exit(
            f"Testes recusados: '{host}' não é um banco local.", returncode=1
        )
    recriar_banco()
