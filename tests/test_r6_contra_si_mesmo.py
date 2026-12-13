"""R6: um jogador não joga contra si mesmo (garantida pela PK de Joga)."""

import psycopg
import pytest

from ajuda import novo_jogo, rodar, um_valor


def test_mesmo_jogador_nas_duas_cores_falha():
    with pytest.raises(psycopg.errors.UniqueViolation) as erro:
        rodar(novo_jogo(brancas=101, pretas=101))
    assert erro.value.diag.constraint_name == "pk_joga"


def test_dois_jogadores_diferentes_passa():
    rodar(novo_jogo(brancas=101, pretas=103))
    assert um_valor("SELECT count(DISTINCT num_associado) FROM Joga "
                    "WHERE num_consecutivo = 99") == 2