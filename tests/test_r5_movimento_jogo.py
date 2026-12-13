"""R5: todo jogo tem pelo menos um movimento.

No seed: o jogo 5 tem um único movimento; o jogo 1
tem três.
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor

JOGO_SEM_MOVIMENTO = """
    INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao,
                      cod_hotel, cod_jornada, num_arbitro)
    VALUES (99, 100, 1, 1, 4, 201);
    INSERT INTO Joga VALUES (99, 102, 'Brancas'), (99, 103, 'Pretas');
"""


def test_jogo_novo_sem_movimento_falha_no_commit():
    mensagem = espera_erro(JOGO_SEM_MOVIMENTO, "R5")
    assert "99" in mensagem
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 99") == 0


def test_jogo_novo_com_movimento_passa():
    rodar(novo_jogo())
    assert um_valor("SELECT count(*) FROM Movimento WHERE num_consecutivo = 99") == 1


def test_apagar_o_ultimo_movimento_falha_no_commit():
    espera_erro("DELETE FROM Movimento WHERE num_consecutivo = 5", "R5")
    assert um_valor("SELECT count(*) FROM Movimento WHERE num_consecutivo = 5") == 1


def test_mover_o_ultimo_movimento_para_outro_jogo_falha_no_commit():
    espera_erro("UPDATE Movimento SET num_consecutivo = 1, num_ordem = 4 "
                "WHERE num_consecutivo = 5", "R5")


def test_apagar_um_movimento_e_deixar_outros_passa():
    rodar("DELETE FROM Movimento WHERE num_consecutivo = 1 AND num_ordem = 3")
    assert um_valor("SELECT count(*) FROM Movimento WHERE num_consecutivo = 1") == 2


def test_trocar_o_unico_movimento_na_mesma_transacao_passa():
    rodar("DELETE FROM Movimento WHERE num_consecutivo = 5; "
          "INSERT INTO Movimento VALUES (5, 1, 'd4', NULL);")
    assert um_valor("SELECT jogada FROM Movimento WHERE num_consecutivo = 5") == "d4"


def test_apagar_o_jogo_inteiro_nao_dispara_r5():
    # Os Movimento somem em cascata junto com o jogo 1.
    rodar("DELETE FROM Jogo WHERE num_consecutivo = 1")
    assert um_valor("SELECT count(*) FROM Movimento WHERE num_consecutivo = 1") == 0
