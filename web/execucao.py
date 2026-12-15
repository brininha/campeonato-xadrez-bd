"""Roda uma sequência de comandos numa transação só e conta o que aconteceu.

Usado pelo CRUD, pelo assistente de novo jogo e pelo laboratório. Devolve
também o SQL exato que foi enviado (com os valores no lugar), para a app
mostrar na tela o que o banco recebeu.

Dois modos:
  * gravar:   BEGIN, comandos, COMMIT. Os triggers adiados (R1, R3, R5,
              salão com jogo) são verificados no COMMIT e podem recusar tudo.
  * desfazer: BEGIN, comandos, SET CONSTRAINTS ALL IMMEDIATE, ROLLBACK. O
              SET CONSTRAINTS força os triggers adiados a rodarem ali mesmo,
              então a recusa aparece; o ROLLBACK garante que nada fica gravado.
              É o modo do laboratório.
"""

from dataclasses import dataclass, field
from typing import Any

import psycopg
from psycopg.rows import dict_row

from comum import db
from web.erros import ErroDoBanco, explicar

Comando = tuple[Any, Any]  # (SQL ou sql.Composed, parâmetros ou None)


@dataclass
class Resultado:
    ok: bool
    sql: list[str] = field(default_factory=list)
    erro: ErroDoBanco | None = None

    @property
    def sql_texto(self) -> str:
        return "\n".join(self.sql)


def _como_texto(cursor: psycopg.ClientCursor, comando: Comando) -> str:
    texto = cursor.mogrify(*comando).strip()
    return texto if texto.endswith(";") else texto + ";"


def rodar(comandos: list[Comando], desfazer: bool = False) -> Resultado:
    # Erro de conexão (banco fora do ar) não é capturado aqui: sobe para o
    # tratador da app, que mostra a página "banco fora do ar".
    conn = psycopg.connect(db.url_do_banco(), row_factory=dict_row)
    resultado = Resultado(ok=False, sql=["BEGIN;"])
    try:
        cursor = psycopg.ClientCursor(conn)
        for comando in comandos:
            resultado.sql.append(_como_texto(cursor, comando))
            conn.execute(*comando)
        if desfazer:
            resultado.sql.append("SET CONSTRAINTS ALL IMMEDIATE;")
            conn.execute("SET CONSTRAINTS ALL IMMEDIATE")
            resultado.sql.append("ROLLBACK;")
            conn.rollback()
        else:
            resultado.sql.append("COMMIT;")
            conn.commit()
        resultado.ok = True
    except psycopg.Error as erro:
        conn.rollback()
        resultado.erro = explicar(erro)
        if resultado.sql[-1] not in ("COMMIT;", "ROLLBACK;"):
            resultado.sql.append("ROLLBACK;")
    finally:
        conn.close()
    return resultado
