"""R4: entradas vendidas não passam da capacidade do salão.

No seed: Salão Rei (1,1) tem capacidade 500; o jogo 1 vendeu 450 e o jogo 4
vendeu 500.
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor


def test_jogo_novo_acima_da_capacidade_falha():
    espera_erro(novo_jogo(entradas=501), "R4")


def test_jogo_novo_lotado_passa():
    rodar(novo_jogo(entradas=500))
    assert um_valor("SELECT qtd_entradas_vendidas FROM Jogo WHERE num_consecutivo = 99") == 500


def test_vender_acima_da_capacidade_falha():
    espera_erro("UPDATE Jogo SET qtd_entradas_vendidas = 501 WHERE num_consecutivo = 1", "R4")


def test_mover_jogo_para_salao_menor_falha():
    # Jogo 1 (450 entradas) para o Salão Dama (200), numa data livre.
    espera_erro("UPDATE Jogo SET cod_salao = 2, cod_jornada = 4 "
                "WHERE num_consecutivo = 1", "R4")


def test_reduzir_capacidade_abaixo_das_entradas_falha():
    espera_erro("UPDATE Salao SET capacidade = 499 "
                "WHERE cod_salao = 1 AND cod_hotel = 1", "R4")


def test_reduzir_capacidade_ate_o_maior_publico_passa():
    rodar("UPDATE Salao SET capacidade = 500 WHERE cod_salao = 1 AND cod_hotel = 1")