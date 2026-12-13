"""R3: todo participante (jogador ou árbitro) participa de pelo menos um jogo.

No seed: os jogadores 108 e 110 só jogam o jogo 4; o
árbitro 202 só arbitra o jogo 5 (Tari, da Noruega, x Praggnanandhaa, da Índia).
"""

from ajuda import espera_erro, novo_jogo, rodar, um_valor

NOVO_JOGADOR = """
    INSERT INTO Participante (num_associado, primeiro_nome, num_pais, nivel_jogo, tipo_participante)
    VALUES (150, 'Novo', 1, 5, 'Jogador');
"""
NOVO_ARBITRO = """
    INSERT INTO Participante (num_associado, primeiro_nome, num_pais, nivel_jogo, tipo_participante)
    VALUES (250, 'Nova', 4, NULL, 'Arbitro');
"""


def test_jogador_novo_sem_jogo_falha_no_commit():
    mensagem = espera_erro(NOVO_JOGADOR, "R3")
    assert "150" in mensagem
    assert um_valor("SELECT count(*) FROM Participante WHERE num_associado = 150") == 0


def test_arbitro_novo_sem_jogo_falha_no_commit():
    mensagem = espera_erro(NOVO_ARBITRO, "R3")
    assert "250" in mensagem
    assert um_valor("SELECT count(*) FROM Participante WHERE num_associado = 250") == 0


def test_jogador_novo_com_jogo_na_mesma_transacao_passa():
    rodar(NOVO_JOGADOR + novo_jogo(brancas=150, pretas=103))
    assert um_valor("SELECT count(*) FROM Joga WHERE num_associado = 150") == 1


def test_arbitro_novo_com_jogo_na_mesma_transacao_passa():
    rodar(NOVO_ARBITRO + novo_jogo(arbitro=250))
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_arbitro = 250") == 1


def test_trocar_o_jogador_do_unico_jogo_dele_falha_no_commit():
    # 108 sai do jogo 4 e entra 101; o jogo continua com 2 (R1 ok), mas 108
    # fica sem jogo.
    mensagem = espera_erro("UPDATE Joga SET num_associado = 101 "
                           "WHERE num_consecutivo = 4 AND num_associado = 108", "R3")
    assert "108" in mensagem


def test_trocar_o_arbitro_do_unico_jogo_dele_falha_no_commit():
    # 203 é da Rússia: sem conflito de país no jogo 5 (R2 ok).
    mensagem = espera_erro("UPDATE Jogo SET num_arbitro = 203 WHERE num_consecutivo = 5", "R3")
    assert "202" in mensagem


def test_apagar_o_unico_jogo_de_um_jogador_falha_no_commit():
    # Jogo 4: único de 108 e 110 (a árbitra 201 tem outros).
    espera_erro("DELETE FROM Jogo WHERE num_consecutivo = 4", "R3")
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 4") == 1


def test_apagar_o_unico_jogo_de_um_arbitro_falha_no_commit():
    # Jogo 5: único do árbitro 202. Os jogadores 107 e 109 passam para o
    # jogo 99 na mesma transação, então só o árbitro fica sem jogo.
    mensagem = espera_erro(novo_jogo(brancas=107, pretas=109)
                           + "DELETE FROM Jogo WHERE num_consecutivo = 5;", "R3")
    assert "202" in mensagem


def test_apagar_jogo_de_quem_tem_outros_jogos_passa():
    # Jogo 1: 101, 103 e a árbitra 201 aparecem em outros jogos.
    rodar("DELETE FROM Jogo WHERE num_consecutivo = 1")
    assert um_valor("SELECT count(*) FROM Jogo WHERE num_consecutivo = 1") == 0
