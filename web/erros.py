"""Traduz os erros do PostgreSQL para mensagens que a app mostra.

Quando o banco recusa um comando, o psycopg levanta uma exceção com:
  * sqlstate:  código do tipo de erro (23505 = UNIQUE, 23514 = CHECK, ...)
  * diag.message_primary:  a mensagem do banco; nos triggers, "R<n>: ..."
  * diag.constraint_name:  a constraint violada (PK, FK, UNIQUE, CHECK)
A app não reimplementa regra nenhuma: só mostra o que o banco disse.
"""

import re
from dataclasses import dataclass

import psycopg

# Tipo de erro por código SQLSTATE (só os que a app costuma ver).
TIPOS = {
    "23505": "Valor repetido (UNIQUE ou chave primária)",
    "23503": "Referência inválida (chave estrangeira)",
    "23502": "Campo obrigatório vazio (NOT NULL)",
    "23514": "Valor fora do permitido (CHECK)",
    "22008": "Data inválida",
    "22P02": "Valor com formato inválido",
    "P0001": "Regra do campeonato (trigger)",
    "42883": "Função ainda não criada no banco",
}

# Prefixo das mensagens dos triggers: "R4: ...", e também "Salao: ..." e
# "Tipo: ..." para as regras que o enunciado não numera (Frentes 3 e 4).
REGRA = re.compile(r"^(R\d+|Salao|Tipo):")


@dataclass
class ErroDoBanco:
    tipo: str        # descrição do tipo de erro
    mensagem: str    # mensagem do banco, como veio
    regra: str | None       # "R4", "Salao" ou "Tipo" quando a mensagem vem de um trigger
    constraint: str | None  # nome da constraint, quando houver
    sqlstate: str | None

    @property
    def marcadores(self) -> set[str]:
        """O que identifica a recusa: a regra (R<n>) e/ou a constraint."""
        return {m for m in (self.regra, self.constraint) if m}


def explicar(erro: psycopg.Error) -> ErroDoBanco:
    diag = erro.diag
    mensagem = (diag.message_primary or str(erro)).strip()
    achou = REGRA.match(mensagem)
    return ErroDoBanco(
        tipo=TIPOS.get(erro.sqlstate or "", "Erro do banco"),
        mensagem=mensagem,
        regra=achou.group(1) if achou else None,
        constraint=diag.constraint_name,
        sqlstate=erro.sqlstate,
    )
