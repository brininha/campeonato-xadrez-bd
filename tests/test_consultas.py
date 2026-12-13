"""Testes das 5 consultas no seed (Frente 2).

Os resultados esperados foram calculados à mão a partir de db/04_seed.sql
e estão documentados no cabeçalho daquele arquivo e em db/README.md.
Cada variação de parâmetro (X, Y, Z) tem um caso que entra e um que fica
de fora.
"""

from datetime import date

from comum import db


def _tuplas(linhas: list[dict], colunas: list[str]) -> list[tuple]:
    """Converte as linhas em tuplas ordenadas, para comparar conjuntos."""
    return sorted(tuple(linha[c] for c in colunas) for linha in linhas)


# ----------------------------------------------------------------------------
# Consulta 1: hotel com mais jogos (empates incluídos), filtro Z = datas
# ----------------------------------------------------------------------------

def test_consulta_1_sem_filtro():
    linhas = db.chamar_funcao("consulta_1", None, None)
    assert _tuplas(linhas, ["hotel", "jogos"]) == [("Hotel Xadrez Real", 4)]


def test_consulta_1_um_dia():
    # 15/11: Xadrez Real tem 2 jogos (1 e 2), Grand Plaza tem 1 (o 3).
    linhas = db.chamar_funcao("consulta_1", date(2024, 11, 15), date(2024, 11, 15))
    assert _tuplas(linhas, ["hotel", "jogos"]) == [("Hotel Xadrez Real", 2)]


def test_consulta_1_empate():
    # 16/11 a 17/11: Xadrez Real e Bispo Branco têm 2 cada; Grand Plaza, 1.
    # Os dois primeiros devem aparecer juntos (RANK, não MAX).
    linhas = db.chamar_funcao("consulta_1", date(2024, 11, 16), date(2024, 11, 17))
    assert _tuplas(linhas, ["hotel", "jogos"]) == [
        ("Hotel Bispo Branco", 2),
        ("Hotel Xadrez Real", 2),
    ]


def test_consulta_1_filtro_pais():
    # p_pais = 'Estados Unidos': contam só jogos com jogador americano.
    # São os jogos 2 (Nakamura), 3 e 6 (Caruana) e 8 (Nakamura):
    # Bispo Branco fica com 2 (6 e 8), Xadrez Real com 1 (o 2), Grand Plaza
    # com 1 (o 3) -> o vencedor muda para o Bispo Branco.
    linhas = db.chamar_funcao("consulta_1", None, None, "Estados Unidos")
    assert _tuplas(linhas, ["hotel", "jogos"]) == [("Hotel Bispo Branco", 2)]


def test_consulta_1_filtro_pais_empate():
    # p_pais = 'Índia': jogos 3 (Grand Plaza), 5 (Xadrez Real) e 8
    # (Bispo Branco) -> os três hotéis empatam com 1 jogo cada.
    linhas = db.chamar_funcao("consulta_1", None, None, "Índia")
    assert _tuplas(linhas, ["hotel", "jogos"]) == [
        ("Grand Plaza Hotel", 1),
        ("Hotel Bispo Branco", 1),
        ("Hotel Xadrez Real", 1),
    ]


# ----------------------------------------------------------------------------
# Consulta 2: árbitros de jogos com jogadores do país X
# ----------------------------------------------------------------------------

def test_consulta_2_brasil():
    # Anika apitou o jogo 2 (Mekhitarian, brasileiro); Helena apitou os
    # jogos 4 (Leitão) e 7 (Mekhitarian) e aparece uma vez só (DISTINCT).
    linhas = db.chamar_funcao("consulta_2", "Brasil")
    assert _tuplas(linhas, ["nome", "pais"]) == [
        ("Anika Sharma", "Índia"),
        ("Helena Duarte", "Estados Unidos"),
    ]


def test_consulta_2_noruega():
    # Noruegueses: Carlsen (jogos 1 e 6) e Tari (jogo 5).
    # Árbitros: Helena (jogo 1), Anika (jogo 6) e Rafael Lima (jogo 5).
    linhas = db.chamar_funcao("consulta_2", "Noruega")
    assert _tuplas(linhas, ["nome", "pais"]) == [
        ("Anika Sharma", "Índia"),
        ("Helena Duarte", "Estados Unidos"),
        ("Rafael Lima", "Brasil"),
    ]


def test_consulta_2_pais_fora_do_campeonato():
    # Nome que não existe em Pais.nome: nenhum jogo tem jogador dele.
    linhas = db.chamar_funcao("consulta_2", "Japão")
    assert linhas == []


def test_consulta_2_filtro_data():
    # Brasil + só 15/11: dos 3 jogos do dia, só o 2 tem jogador brasileiro
    # (Mekhitarian) -> só a Anika, sua árbitra. Helena fica de fora porque
    # os jogos que ela apitou nesse dia não têm brasileiro.
    linhas = db.chamar_funcao("consulta_2", "Brasil", None, date(2024, 11, 15))
    assert _tuplas(linhas, ["nome", "pais"]) == [("Anika Sharma", "Índia")]


def test_consulta_2_filtro_hotel():
    # Brasil + só Grand Plaza (2): o único jogo com brasileiro é o 7
    # (Mekhitarian), arbitrado por Helena.
    linhas = db.chamar_funcao("consulta_2", "Brasil", 2)
    assert _tuplas(linhas, ["nome", "pais"]) == [("Helena Duarte", "Estados Unidos")]


# ----------------------------------------------------------------------------
# Consulta 3: jogadores que só jogaram onde estavam hospedados
# ----------------------------------------------------------------------------

def test_consulta_3():
    # Entram: Carlsen, Nepomniachtchi, Caruana, Praggnanandhaa, Leitão.
    # Ficam fora: Mekhitarian, Gukesh, Tari, Nakamura e Dubov (jogaram num
    # hotel/dia sem hospedagem). Árbitros nunca aparecem.
    linhas = db.chamar_funcao("consulta_3")
    assert _tuplas(linhas, ["nome"]) == [
        ("Fabiano Caruana",),
        ("Ian Nepomniachtchi",),
        ("Magnus Carlsen",),
        ("Praggnanandhaa Rameshbabu",),
        ("Rafael Leitão",),
    ]


def test_consulta_3_filtro_pais():
    # Só jogadores noruegueses: Carlsen entra; Tari fica de fora
    # (jogou no Xadrez Real hospedado só no Grand Plaza).
    linhas = db.chamar_funcao("consulta_3", "Noruega")
    assert _tuplas(linhas, ["nome"]) == [("Magnus Carlsen",)]


def test_consulta_3_filtro_hotel():
    # Considerando só os jogos do Bispo Branco (6 e 8): Carlsen e Caruana
    # estavam hospedados lá nas datas; Nakamura e Gukesh, não.
    linhas = db.chamar_funcao("consulta_3", None, 3)
    assert _tuplas(linhas, ["nome"]) == [
        ("Fabiano Caruana",),
        ("Magnus Carlsen",),
    ]


# ----------------------------------------------------------------------------
# Consulta 4: quem foi jogador E árbitro (histórico + papel atual)
# ----------------------------------------------------------------------------

def test_consulta_4():
    # Olga (jogadora em 2021, árbitra hoje), Tari (árbitro em 2024, jogador
    # hoje) e Rafael Lima (jogador em 2021 e árbitro em 2023, só histórico).
    linhas = db.chamar_funcao("consulta_4")
    assert _tuplas(linhas, ["nome"]) == [
        ("Aryan Tari",),
        ("Olga Volkova",),
        ("Rafael Lima",),
    ]


def test_consulta_4_filtro_pais():
    # Só brasileiros: dos três, apenas Rafael Lima é do Brasil.
    linhas = db.chamar_funcao("consulta_4", "Brasil")
    assert _tuplas(linhas, ["nome"]) == [("Rafael Lima",)]


def test_consulta_4_filtro_campeonato():
    # Histórico restrito ao campeonato 1 (2021): Olga (jogadora em 2021,
    # árbitra hoje) e Rafael Lima (idem) entram; Tari fica de fora porque
    # seu papel de árbitro foi no campeonato 3.
    linhas = db.chamar_funcao("consulta_4", None, 1)
    assert _tuplas(linhas, ["nome"]) == [
        ("Olga Volkova",),
        ("Rafael Lima",),
    ]


def test_consulta_4_so_historico():
    # p_so_historico = TRUE: os dois papéis precisam vir só do histórico.
    # Só Rafael Lima foi Jogador (2021) e Árbitro (2023) em campeonatos.
    linhas = db.chamar_funcao("consulta_4", None, None, True)
    assert _tuplas(linhas, ["nome"]) == [("Rafael Lima",)]


# ----------------------------------------------------------------------------
# Consulta 5: programação por hotel, data e nome do salão
# ----------------------------------------------------------------------------

COLUNAS_5 = [
    "jogo", "data", "hotel", "salao",
    "brancas", "pais_brancas", "pretas", "pais_pretas",
    "arbitro", "pais_arbitro",
]


def test_consulta_5_sem_filtro_ordem():
    # Ordem: nome do hotel, data, nome do salão. No Xadrez Real a Dama
    # vem antes do Rei (nome, não código): 2 antes de 1.
    linhas = db.chamar_funcao("consulta_5", None, None, None)
    assert [linha["jogo"] for linha in linhas] == [3, 7, 6, 8, 2, 1, 5, 4]


def test_consulta_5_conteudo_do_jogo_1():
    linhas = db.chamar_funcao("consulta_5", None, None, None)
    jogo1 = next(linha for linha in linhas if linha["jogo"] == 1)
    assert jogo1 == {
        "jogo": 1,
        "data": date(2024, 11, 15),
        "hotel": "Hotel Xadrez Real",
        "salao": "Salão Rei",
        "brancas": "Magnus Carlsen",
        "pais_brancas": "Noruega",
        "pretas": "Ian Nepomniachtchi",
        "pais_pretas": "Rússia",
        "arbitro": "Helena Duarte",
        "pais_arbitro": "Estados Unidos",
    }


def test_consulta_5_filtro_hotel():
    # Y = Hotel Xadrez Real (cod 1): jogos 2, 1, 5, 4.
    linhas = db.chamar_funcao("consulta_5", 1, None, None)
    assert [linha["jogo"] for linha in linhas] == [2, 1, 5, 4]
    assert {linha["hotel"] for linha in linhas} == {"Hotel Xadrez Real"}


def test_consulta_5_filtro_hotel_e_datas():
    # Y = Hotel Xadrez Real, Z = 16/11: só os jogos 5 e 4.
    linhas = db.chamar_funcao("consulta_5", 1, date(2024, 11, 16), date(2024, 11, 16))
    assert [linha["jogo"] for linha in linhas] == [5, 4]
