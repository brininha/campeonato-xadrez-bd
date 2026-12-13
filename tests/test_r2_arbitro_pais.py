"""R2: o árbitro não arbitra jogador do mesmo país.

No seed: árbitro 202 é do Brasil, 201 dos EUA; jogadores 102 e 108 são do
Brasil, 104 dos EUA.
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor


def test_jogo_novo_com_arbitro_do_mesmo_pais_falha():
    espera_erro(novo_jogo(arbitro=202, brancas=102), "R2")
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 99") == 0


def test_jogo_novo_com_arbitro_de_outro_pais_passa():
    rodar(novo_jogo(arbitro=202, brancas=101, pretas=103))
    assert um_valor("SELECT count(*) FROM Joga WHERE num_consecutivo = 99") == 2


def test_trocar_o_jogador_por_um_do_pais_do_arbitro_falha():
    # Jogo 1 tem árbitra dos EUA; 104 é dos EUA.
    espera_erro("UPDATE Joga SET num_associado = 104 "
                "WHERE num_consecutivo = 1 AND cor = 'Brancas'", "R2")


def test_trocar_o_arbitro_por_um_do_pais_do_jogador_falha():
    # Jogo 2 tem o brasileiro Mekhitarian; 202 é do Brasil.
    espera_erro("UPDATE Jogo SET num_arbitro = 202 WHERE num_consecutivo = 2", "R2")


def test_mudar_o_pais_do_jogador_falha():
    # Carlsen (101) joga o jogo 1, arbitrado por uma estadunidense (país 2).
    espera_erro("UPDATE Participante SET num_pais = 2 WHERE num_associado = 101", "R2")


def test_mudar_o_pais_do_arbitro_falha():
    # Helena (201) passaria a ser da Noruega (4), como Carlsen no jogo 1.
    espera_erro("UPDATE Participante SET num_pais = 4 WHERE num_associado = 201", "R2")


def test_mudar_para_um_pais_sem_conflito_passa():
    # Nenhum jogo arbitrado por Helena (201) tem indiano (país 3).
    rodar("UPDATE Participante SET num_pais = 3 WHERE num_associado = 201")
    assert um_valor("SELECT num_pais FROM Participante WHERE num_associado = 201") == 3