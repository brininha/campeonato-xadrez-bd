"""R1: todo jogo tem exatamente dois jogadores.

O 3º jogador é recusado na hora. No seed: o jogo 1 tem 101 x 103, com árbitra
dos EUA; 107 (Índia) é um jogador de fora dele.
"""

import psycopg
import pytest

from ajuda import espera_erro, novo_jogo, rodar, um_valor
from comum import db

JOGO_99 = """
    INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao,
                      cod_hotel, cod_jornada, num_arbitro)
    VALUES (99, 100, 1, 1, 4, 201);
    INSERT INTO Movimento VALUES (99, 1, 'e4', NULL);
"""


def test_jogo_novo_com_um_jogador_falha_no_commit():
    mensagem = espera_erro(JOGO_99 + "INSERT INTO Joga VALUES (99, 102, 'Brancas');", "R1")
    assert "99" in mensagem
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 99") == 0


def test_jogo_novo_sem_jogador_falha_no_commit():
    espera_erro(JOGO_99, "R1")


def test_tirar_um_jogador_falha_no_commit():
    # 101 continua no jogo 6, então a R3 não entra na frente.
    espera_erro("DELETE FROM Joga WHERE num_consecutivo = 1 AND num_associado = 101", "R1")
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 1") == 2


def test_terceiro_jogador_falha_na_hora():
    with db.conectar() as conn:
        with pytest.raises(psycopg.errors.RaiseException) as erro:
            conn.execute("INSERT INTO Joga VALUES (1, 107, 'Brancas')")
        # O erro saiu no INSERT, antes de qualquer COMMIT.
        assert erro.value.diag.message_primary.startswith("R1:")
        conn.rollback()
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 1") == 2


def test_mover_jogador_para_jogo_completo_falha_na_hora():
    with db.conectar() as conn:
        with pytest.raises(psycopg.errors.RaiseException) as erro:
            conn.execute("UPDATE Joga SET num_consecutivo = 1 "
                         "WHERE num_consecutivo = 5 AND num_associado = 107")
        assert erro.value.diag.message_primary.startswith("R1:")
        conn.rollback()


def test_dois_jogadores_com_a_mesma_cor_falha():
    with pytest.raises(psycopg.errors.UniqueViolation) as erro:
        rodar(JOGO_99 + "INSERT INTO Joga VALUES (99, 102, 'Brancas'), (99, 103, 'Brancas');")
    assert erro.value.diag.constraint_name == "uq_joga_cor"


def test_jogo_novo_com_dois_jogadores_e_movimento_passa():
    rodar(novo_jogo(brancas=102, pretas=103))
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 99") == 2
    assert um_valor("SELECT count(DISTINCT cor) FROM Joga WHERE num_consecutivo = 99") == 2


def test_trocar_um_jogador_na_mesma_transacao_passa():
    # Sai 101 (que continua no jogo 6) e entra 107: no COMMIT o jogo tem 2.
    rodar("DELETE FROM Joga WHERE num_consecutivo = 1 AND num_associado = 101; "
          "INSERT INTO Joga VALUES (1, 107, 'Brancas');")
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 1") == 2


def test_apagar_o_jogo_inteiro_nao_dispara_r1():
    # Os Joga somem em cascata; 101, 103 e a árbitra 201 têm outros jogos e
    # o Salão Rei continua com o jogo 4.
    rodar("DELETE FROM Jogo WHERE num_consecutivo = 1")
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 1") == 0
