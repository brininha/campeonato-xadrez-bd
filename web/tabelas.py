"""Descrição das 13 tabelas para o CRUD genérico.

Cada tabela diz suas colunas, quais formam a chave primária e de onde vêm as
opções das chaves estrangeiras. Com isso, o mesmo código (web/cadastros.py)
lista, cria, edita e apaga em qualquer tabela, sempre com SQL puro.

Chave estrangeira composta (Salão = cod_salao + cod_hotel) vira um único
campo de escolha cujo valor é "cod_salao-cod_hotel".
"""

from dataclasses import dataclass, field

# Opções das chaves estrangeiras: cada SELECT devolve (valor, rotulo).
REF_PAIS = "SELECT num_pais::text AS valor, nome AS rotulo FROM Pais ORDER BY nome"
REF_HOTEL = "SELECT cod_hotel::text AS valor, nome AS rotulo FROM Hotel ORDER BY nome"
REF_SALAO = """
SELECT s.cod_salao || '-' || s.cod_hotel AS valor, h.nome || ' · ' || s.nome AS rotulo
FROM Salao s JOIN Hotel h ON h.cod_hotel = s.cod_hotel ORDER BY h.nome, s.nome"""
REF_MEIO = "SELECT cod_meio::text AS valor, tipo_meio_transmissao AS rotulo FROM MeioTransmissao ORDER BY 2"
REF_CAMPEONATO = "SELECT cod_campeonato::text AS valor, nome AS rotulo FROM CampeonatoParticipado ORDER BY nome"
_PESSOA = """
SELECT num_associado::text AS valor,
       concat_ws(' ', primeiro_nome, sobrenome) || ' (' || num_associado || ')' AS rotulo
FROM Participante {filtro} ORDER BY primeiro_nome, sobrenome"""
REF_PARTICIPANTE = _PESSOA.format(filtro="")
REF_JOGADOR = _PESSOA.format(filtro="WHERE tipo_participante = 'Jogador'")
REF_ARBITRO = _PESSOA.format(filtro="WHERE tipo_participante = 'Arbitro'")
REF_JORNADA = """
SELECT cod_jornada::text AS valor,
       'Jornada ' || cod_jornada || ' · ' || to_char(make_date(ano, mes, dia), 'DD/MM/YYYY') AS rotulo
FROM Jornada ORDER BY make_date(ano, mes, dia), cod_jornada"""
REF_JOGO = """
SELECT num_consecutivo::text AS valor, 'Jogo ' || num_consecutivo AS rotulo
FROM Jogo ORDER BY num_consecutivo"""


@dataclass
class Campo:
    nome: str                      # nome do campo no formulário
    rotulo: str
    tipo: str = "int"              # int | texto | data | escolha | ref
    pk: bool = False
    obrigatorio: bool = True
    tamanho: int | None = None     # VARCHAR(n)
    opcoes: list[str] | None = None  # tipo "escolha": valores fixos (CHECK ... IN)
    ref: str | None = None         # tipo "ref": SELECT valor, rotulo
    colunas: tuple[str, ...] = ()  # colunas do banco; padrão: (nome,)

    def __post_init__(self):
        if not self.colunas:
            self.colunas = (self.nome,)


@dataclass
class Tabela:
    nome: str                      # nome no banco
    titulo: str
    descricao: str
    campos: list[Campo]
    ordem: str                     # ORDER BY da listagem (colunas do banco)
    criar_em: str | None = None    # rota própria para criar (ex.: assistente de jogo)
    colunas_lista: list[str] = field(default_factory=list)  # campos mostrados na lista

    @property
    def colunas(self) -> list[str]:
        return [c for campo in self.campos for c in campo.colunas]

    @property
    def colunas_pk(self) -> list[str]:
        return [c for campo in self.campos if campo.pk for c in campo.colunas]

    @property
    def campos_lista(self) -> list[Campo]:
        if not self.colunas_lista:
            return self.campos
        return [c for c in self.campos if c.nome in self.colunas_lista]


def _opcional(nome, rotulo, tamanho, tipo="texto"):
    return Campo(nome, rotulo, tipo, obrigatorio=False, tamanho=tamanho)


ENDERECO = [
    _opcional("telefone_contato", "Telefone", 15),
    _opcional("logradouro", "Logradouro", 100),
    _opcional("num", "Número", 10),
    _opcional("bairro", "Bairro", 50),
    _opcional("cidade", "Cidade", 50),
    _opcional("estado", "UF", 2),
    _opcional("cep", "CEP (só números)", 8),
]

TABELAS: dict[str, Tabela] = {
    "paises": Tabela(
        "Pais", "Países", "Países representados e quantos clubes de xadrez cada um tem.",
        [
            Campo("num_pais", "Número", pk=True),
            Campo("nome", "Nome", "texto", tamanho=25),
            Campo("qtd_clubes_xadrez", "Clubes de xadrez"),
        ],
        ordem="nome",
    ),
    "hoteis": Tabela(
        "Hotel", "Hotéis", "Hotéis onde os jogos acontecem e os participantes se hospedam.",
        [Campo("cod_hotel", "Código", pk=True), Campo("nome", "Nome", "texto", tamanho=50), *ENDERECO],
        ordem="nome",
        colunas_lista=["cod_hotel", "nome", "telefone_contato", "cidade", "estado"],
    ),
    "saloes": Tabela(
        "Salao", "Salões", "Salões de cada hotel. O código só é único dentro do hotel.",
        [
            Campo("cod_hotel", "Hotel", "ref", pk=True, ref=REF_HOTEL),
            Campo("cod_salao", "Código no hotel", pk=True),
            Campo("nome", "Nome", "texto", tamanho=50),
            Campo("capacidade", "Capacidade"),
        ],
        ordem="cod_hotel, cod_salao",
    ),
    "meios": Tabela(
        "MeioTransmissao", "Meios de transmissão", "Rádio, TV, internet etc.",
        [
            Campo("cod_meio", "Código", pk=True),
            Campo("tipo_meio_transmissao", "Tipo", "texto", tamanho=50),
        ],
        ordem="cod_meio",
    ),
    "transmissoes": Tabela(
        "TransmissaoSalao", "Transmissões por salão", "Quais meios transmitem cada salão.",
        [
            Campo("salao", "Salão", "ref", pk=True, ref=REF_SALAO, colunas=("cod_salao", "cod_hotel")),
            Campo("cod_meio", "Meio", "ref", pk=True, ref=REF_MEIO),
        ],
        ordem="cod_hotel, cod_salao, cod_meio",
    ),
    "campeonatos": Tabela(
        "CampeonatoParticipado", "Campeonatos anteriores",
        "Campeonatos de que os participantes já participaram (histórico).",
        [Campo("cod_campeonato", "Código", pk=True), Campo("nome", "Nome", "texto", tamanho=50)],
        ordem="cod_campeonato",
    ),
    "participantes": Tabela(
        "Participante", "Participantes",
        "Jogadores e árbitros. Pela R3, um participante novo só é aceito junto com um jogo dele.",
        [
            Campo("num_associado", "Nº de associado", pk=True),
            Campo("primeiro_nome", "Primeiro nome", "texto", tamanho=25),
            _opcional("nome_meio", "Nome do meio", 25),
            _opcional("sobrenome", "Sobrenome", 25),
            Campo("num_pais", "País", "ref", ref=REF_PAIS),
            Campo("tipo_participante", "Tipo", "escolha", opcoes=["Jogador", "Arbitro"]),
            Campo("nivel_jogo", "Nível (1 a 10, só jogador)", obrigatorio=False),
            *ENDERECO,
        ],
        ordem="num_associado",
        colunas_lista=["num_associado", "primeiro_nome", "sobrenome", "num_pais",
                       "tipo_participante", "nivel_jogo"],
    ),
    "participacoes": Tabela(
        "Participacao", "Histórico de participação",
        "Papel de cada participante em campeonatos anteriores.",
        [
            Campo("num_associado", "Participante", "ref", pk=True, ref=REF_PARTICIPANTE),
            Campo("cod_campeonato", "Campeonato", "ref", pk=True, ref=REF_CAMPEONATO),
            Campo("papel_desempenhado", "Papel", "escolha", opcoes=["Jogador", "Arbitro"]),
        ],
        ordem="num_associado, cod_campeonato",
    ),
    "hospedagens": Tabela(
        "Hospedagem", "Hospedagens", "Quem ficou em qual hotel, e quando (datas inclusivas).",
        [
            Campo("num_associado", "Participante", "ref", pk=True, ref=REF_PARTICIPANTE),
            Campo("cod_hotel", "Hotel", "ref", pk=True, ref=REF_HOTEL),
            Campo("dt_inicio", "Entrada", "data"),
            Campo("dt_fim", "Saída", "data"),
        ],
        ordem="num_associado, cod_hotel",
    ),
    "jornadas": Tabela(
        "Jornada", "Jornadas", "Dias de jogo. Duas jornadas podem cair na mesma data.",
        [
            Campo("cod_jornada", "Código", pk=True),
            Campo("dia", "Dia"),
            Campo("mes", "Mês"),
            Campo("ano", "Ano"),
        ],
        ordem="ano, mes, dia, cod_jornada",
    ),
    "jogos": Tabela(
        "Jogo", "Jogos",
        "Partidas do campeonato. Um jogo novo nasce pelo assistente, junto com os jogadores e o 1º movimento.",
        [
            Campo("num_consecutivo", "Número", pk=True),
            Campo("salao", "Salão", "ref", ref=REF_SALAO, colunas=("cod_salao", "cod_hotel")),
            Campo("cod_jornada", "Jornada", "ref", ref=REF_JORNADA),
            Campo("num_arbitro", "Árbitro", "ref", ref=REF_ARBITRO),
            Campo("qtd_entradas_vendidas", "Entradas vendidas"),
        ],
        ordem="num_consecutivo",
        criar_em="/novo-jogo",
    ),
    "joga": Tabela(
        "Joga", "Jogadores por jogo", "Quem jogou cada partida, e com qual cor.",
        [
            Campo("num_consecutivo", "Jogo", "ref", pk=True, ref=REF_JOGO),
            Campo("num_associado", "Jogador", "ref", pk=True, ref=REF_JOGADOR),
            Campo("cor", "Cor", "escolha", opcoes=["Brancas", "Pretas"]),
        ],
        ordem="num_consecutivo, cor",
    ),
    "movimentos": Tabela(
        "Movimento", "Movimentos", "Jogadas de cada partida, na ordem.",
        [
            Campo("num_consecutivo", "Jogo", "ref", pk=True, ref=REF_JOGO),
            Campo("num_ordem", "Ordem", pk=True),
            Campo("jogada", "Jogada", "texto", tamanho=50),
            _opcional("comentario", "Comentário", 255),
        ],
        ordem="num_consecutivo, num_ordem",
    ),
}
