"""Salão (1,n) em Celebra: todo salão sedia pelo menos um jogo.

No seed: o Salão Atlântico (1, 2) só tem o jogo 3
(300 entradas, em 15/11), cujos jogadores e árbitra têm outros jogos; o
Salão Copacabana (2, 2) comporta 150 e está livre em 15/11.
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor

NOVO_SALAO = "INSERT INTO Salao VALUES (3, 1, 'Salão Bispo', 300);"


def test_salao_novo_sem_jogo_falha_no_commit():
    mensagem = espera_erro(NOVO_SALAO, "Salao")
    assert "salão 3 do hotel 1" in mensagem
    assert um_valor("SELECT count(*) FROM Salao WHERE cod_salao = 3 AND cod_hotel = 1") == 0


def test_salao_novo_com_jogo_na_mesma_transacao_passa():
    rodar(NOVO_SALAO + novo_jogo(salao=3, hotel=1))
    assert um_valor("SELECT count(*) FROM Jogo WHERE cod_salao = 3 AND cod_hotel = 1") == 1


def test_apagar_o_unico_jogo_do_salao_falha_no_commit():
    espera_erro("DELETE FROM Jogo WHERE num_consecutivo = 3", "Salao")
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 3") == 1


def test_mover_o_unico_jogo_para_outro_salao_falha_no_commit():
    # Com 100 entradas o jogo cabe no Salão Copacabana (R4 ok).
    espera_erro("UPDATE Jogo SET cod_salao = 2, qtd_entradas_vendidas = 100 "
                "WHERE num_consecutivo = 3", "Salao")
    assert um_valor("SELECT cod_salao FROM Jogo WHERE num_consecutivo = 3") == 1


def test_apagar_jogo_de_salao_com_outros_jogos_passa():
    # O Salão Rei (1, 1) tem os jogos 1 e 4.
    rodar("DELETE FROM Jogo WHERE num_consecutivo = 1")
    assert um_valor("SELECT count(*) FROM Jogo WHERE cod_salao = 1 AND cod_hotel = 1") == 1


def test_apagar_o_salao_inteiro_nao_dispara_a_regra():
    # O jogo 3 some em cascata junto com o Salão Atlântico.
    rodar("DELETE FROM Salao WHERE cod_salao = 1 AND cod_hotel = 2")
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 3") == 0
