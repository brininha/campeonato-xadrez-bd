"""Configuração do pytest.

Antes de rodar os testes, o banco é recriado do zero executando os arquivos
de db/ na mesma ordem do reset.sql (schema -> restrições -> consultas ->
seed). Isso é feito em Python porque os arquivos .sql não podem ser passados
diretos ao psycopg (eles contêm vários comandos e corpos de função com $$).

ATENÇÃO: isso APAGA todos os dados do banco apontado por DATABASE_URL.
Use só no banco local de desenvolvimento.
"""

import re
import sys
from pathlib import Path

import psycopg
import pytest

# A raiz do repositório precisa estar no caminho para "import comum" funcionar.
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from comum import db  # noqa: E402

ARQUIVOS = (
    "01_schema.sql",
    "02_restricoes.sql",
    "03_consultas.sql",
    "04_seed.sql",
)

_TAG_DOLLAR = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$")


def _dividir_comandos(sql_texto: str) -> list[str]:
    """Separa um script SQL em comandos no ';', ignorando ';' dentro de
    strings ('...'), comentários (-- e /* */) e corpos de função ($$...$$)."""
    comandos = []
    atual: list[str] = []
    i, n = 0, len(sql_texto)
    while i < n:
        dois = sql_texto[i : i + 2]
        if dois == "--":
            fim = sql_texto.find("\n", i)
            i = n if fim == -1 else fim
            continue
        if dois == "/*":
            fim = sql_texto.find("*/", i + 2)
            i = n if fim == -1 else fim + 2
            continue
        if sql_texto[i] == "'":
            j = i + 1
            while j < n:
                if sql_texto[j] == "'":
                    if sql_texto[j + 1 : j + 2] == "'":
                        j += 2
                        continue
                    break
                j += 1
            atual.append(sql_texto[i : j + 1])
            i = j + 1
            continue
        if sql_texto[i] == "$":
            tag = _TAG_DOLLAR.match(sql_texto, i)
            if tag:
                fim = sql_texto.find(tag.group(0), tag.end())
                atual.append(sql_texto[i : (n if fim == -1 else fim + len(tag.group(0)))])
                i = n if fim == -1 else fim + len(tag.group(0))
                continue
        if sql_texto[i] == ";":
            comando = "".join(atual).strip()
            if comando:
                comandos.append(comando)
            atual = []
            i += 1
            continue
        atual.append(sql_texto[i])
        i += 1
    resto = "".join(atual).strip()
    if resto:
        comandos.append(resto)
    return comandos


@pytest.fixture(scope="session", autouse=True)
def banco_recriado():
    """Recria o banco uma vez por sessão de testes, como o reset.sql."""
    with psycopg.connect(db.url_do_banco(), autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        for nome in ARQUIVOS:
            sql_texto = (RAIZ / "db" / nome).read_text(encoding="utf-8")
            for comando in _dividir_comandos(sql_texto):
                conn.execute(comando)
    yield
