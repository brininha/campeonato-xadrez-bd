"""R7: cada salão recebe no máximo um jogo por dia.

No seed: as jornadas 2 e 3 são ambas em 16/11. O jogo 4 está no Salão Rei
(1,1) na jornada 2; o Salão Rei está livre em 17/11 (jornada 4).
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor


def test_mesma_sala_na_mesma_jornada_falha():
    espera_erro(novo_jogo(jornada=2), "R7")


def test_mesma_sala_em_jornadas_diferentes_com_a_mesma_data_falha():
    espera_erro(novo_jogo(jornada=3), "R7")


def test_mesma_sala_em_outro_dia_passa():
    rodar(novo_jogo(jornada=4))
    assert um_valor("SELECT count(*) FROM Jogo "
                    "WHERE cod_salao = 1 AND cod_hotel = 1") == 3


def test_mover_jogo_para_um_dia_ocupado_falha():
    # O jogo 1 (15/11) iria para 16/11, quando o Salão Rei já tem o jogo 4.
    espera_erro("UPDATE Jogo SET cod_jornada = 3 WHERE num_consecutivo = 1", "R7")


def test_mudar_a_data_da_jornada_falha():
    # A jornada 1 (jogo 1 no Salão Rei) passaria para 16/11, dia do jogo 4.
    espera_erro("UPDATE Jornada SET dia = 16 WHERE cod_jornada = 1", "R7")


def test_mudar_a_data_para_um_dia_livre_passa():
    rodar("UPDATE Jornada SET dia = 20 WHERE cod_jornada = 1")