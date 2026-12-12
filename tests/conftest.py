"""Cada teste começa com o banco recriado do zero.

Lê db/reset.sql para saber quais arquivos rodar e em que ordem, e os executa
com o psycopg. Assim os testes não dependem do programa psql (útil para quem
roda o banco pelo Docker).

ATENÇÃO: apaga o esquema public do banco de DATABASE_URL. Por segurança, os
testes só rodam contra um banco local.
"""

import re
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from comum import db

PASTA_DB = Path(__file__).resolve().parent.parent / "db"
HOSTS_LOCAIS = {"", "localhost", "127.0.0.1", "::1", "banco"}


def scripts_do_reset() -> list[Path]:
    """Os arquivos incluídos pelo reset.sql (linhas '\\ir arquivo.sql')."""
    texto = (PASTA_DB / "reset.sql").read_text(encoding="utf-8")
    return [PASTA_DB / nome for nome in re.findall(r"^\\ir\s+(\S+)", texto, re.M)]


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
        pytest.exit(f"Testes recusados: '{host}' não é um banco local.", returncode=1)
    recriar_banco()