"""Coerência de tipos: só árbitro arbitra e só jogador joga."""

from ajuda import espera_erro, novo_jogo, rodar, um_valor


def test_jogador_como_arbitro_falha():
    espera_erro(novo_jogo(arbitro=105), "Tipo")


def test_trocar_arbitro_por_jogador_falha():
    espera_erro("UPDATE Jogo SET num_arbitro = 105 WHERE num_consecutivo = 1", "Tipo")


def test_arbitro_jogando_falha():
    espera_erro(novo_jogo(brancas=204), "Tipo")


def test_trocar_jogador_por_arbitro_falha():
    espera_erro("UPDATE Joga SET num_associado = 204 "
                "WHERE num_consecutivo = 1 AND cor = 'Brancas'", "Tipo")


def test_jogador_com_jogos_virar_arbitro_falha():
    espera_erro("UPDATE Participante SET tipo_participante = 'Arbitro', nivel_jogo = NULL "
                "WHERE num_associado = 101", "Tipo")


def test_arbitro_com_jogos_virar_jogador_falha():
    espera_erro("UPDATE Participante SET tipo_participante = 'Jogador', nivel_jogo = 5 "
                "WHERE num_associado = 201", "Tipo")


def test_tipos_corretos_passam():
    rodar(novo_jogo(arbitro=204, brancas=101, pretas=103))
    assert um_valor("SELECT num_arbitro FROM Jogo WHERE num_consecutivo = 99") == 204