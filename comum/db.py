"""Acesso ao banco, compartilhado pelo menu (cli/) e pela app (web/).

SQL puro com psycopg 3, sem ORM: as regras moram no banco (funções e
triggers); aqui só se abre a conexão e se roda o SQL.

O endereço do banco vem da variável de ambiente DATABASE_URL. Sem ela, usa o
banco local que o docker compose sobe.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

URL_PADRAO = "postgresql://xadrez:xadrez@localhost:5432/xadrez"


def url_do_banco() -> str:
    return os.environ.get("DATABASE_URL") or URL_PADRAO


@contextmanager
def conectar() -> Iterator[psycopg.Connection]:
    """Abre uma conexão cujas linhas vêm como dicionários.

    Ao sair do bloco sem erro, faz COMMIT; com erro, ROLLBACK. Assim os
    triggers adiados (verificados no COMMIT) também barram o bloco inteiro.
    Para várias operações numa transação só (ex.: Jogo + 2 Joga + Movimento):

        with conectar() as conn:
            conn.execute("INSERT INTO Jogo ...", (...))
            conn.execute("INSERT INTO Joga ...", (...))
    """
    with psycopg.connect(url_do_banco(), row_factory=dict_row) as conn:
        yield conn


def consultar(comando: str, params: Any = None) -> list[dict[str, Any]]:
    """Roda um SELECT e devolve todas as linhas."""
    with conectar() as conn:
        return conn.execute(comando, params).fetchall()


def executar(comando: str, params: Any = None) -> int:
    """Roda um INSERT/UPDATE/DELETE numa transação e devolve as linhas afetadas."""
    with conectar() as conn:
        return conn.execute(comando, params).rowcount


def chamar_funcao(nome: str, *args: Any) -> list[dict[str, Any]]:
    """Chama uma função que devolve tabela, ex.: chamar_funcao("consulta_2", "Brasil").

    O nome entra como identificador (escapado), os argumentos como parâmetros.
    """
    comando = sql.SQL("SELECT * FROM {}({})").format(
        sql.Identifier(nome),
        sql.SQL(", ").join(sql.Placeholder() * len(args)),
    )
    with conectar() as conn:
        return conn.execute(comando, args).fetchall()
