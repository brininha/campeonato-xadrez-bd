"""Laboratório de restrições: um botão por regra, que tenta violá-la.

Cada tentativa roda numa transação que termina SEMPRE em ROLLBACK (modo
"desfazer" de web/execucao.py), então o laboratório nunca altera os dados,
nem na app publicada. Antes do ROLLBACK, SET CONSTRAINTS ALL IMMEDIATE faz
os triggers adiados (R1, R3, R5, salão com jogo) rodarem ali mesmo.

Todos os casos partem de um jogo novo VÁLIDO e mudam uma coisa só, para que a
única regra violada seja a do caso. O jogo novo usa:
  * um número de jogo livre (99, ou o próximo depois do maior que existir);
  * uma jornada nova, criada na própria tentativa, num dia sem nenhum jogo,
    para nunca esbarrar na R7 por causa de um jogo cadastrado pela app;
  * do seed (db/04_seed.sql): o Salão Atlântico (salão 1 do Grand Plaza),
    o árbitro Rafael Lima (Brasil), Magnus Carlsen (Noruega) de Brancas e
    Gukesh (Índia) de Pretas, e um movimento.
Os números livres são lidos do banco a cada tentativa (Base), então criar
jogos, participantes ou salões pela app não quebra os casos. Só apagar ou
mudar os registros do seed usados acima é que quebra; aí, "Recarregar o seed".
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import psycopg
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from comum import db
from web import execucao
from web.paginas import templates

router = APIRouter()

SALAO, HOTEL = 1, 2                 # Salão Atlântico, Grand Plaza Hotel
ARBITRO = 202                       # Rafael Lima, Brasil
BRANCAS, PRETAS = 101, 106          # Magnus Carlsen (Noruega), Gukesh (Índia)

BASE_SQL = """
SELECT
  GREATEST(99, (SELECT COALESCE(MAX(num_consecutivo), 0) + 1 FROM Jogo)) AS jogo,
  (SELECT COALESCE(MAX(cod_jornada), 0) + 1 FROM Jornada)               AS jornada,
  (SELECT COALESCE(MAX(make_date(ano, mes, dia)), DATE '2024-11-14') + 1
     FROM Jornada)                                                       AS dia,
  (SELECT capacidade FROM Salao WHERE cod_salao = %(salao)s AND cod_hotel = %(hotel)s)
                                                                         AS capacidade,
  (SELECT COALESCE(MAX(num_associado), 0) + 1 FROM Participante)        AS participante,
  (SELECT COALESCE(MAX(cod_salao), 0) + 1 FROM Salao WHERE cod_hotel = %(hotel)s)
                                                                         AS salao_livre
"""

# Um jogo que já existe: o caso da R7 repete o salão e o dia dele.
OCUPADO_SQL = """
SELECT j.num_consecutivo AS jogo, j.cod_salao AS salao, j.cod_hotel AS hotel,
       s.nome, s.capacidade, make_date(jo.ano, jo.mes, jo.dia) AS dia
  FROM Jogo j
  JOIN Salao s    ON s.cod_salao = j.cod_salao AND s.cod_hotel = j.cod_hotel
  JOIN Jornada jo ON jo.cod_jornada = j.cod_jornada
 ORDER BY j.num_consecutivo
 LIMIT 1
"""


@dataclass(frozen=True)
class Base:
    """Números livres no banco agora, para montar os casos sem colidir."""
    jogo: int
    jornada: int
    dia: date
    capacidade: int
    participante: int
    salao_livre: int
    ocupado: dict | None     # jogo existente para a R7 (None se não houver jogo)

    @classmethod
    def ler(cls) -> "Base":
        with db.conectar() as conn:
            base = conn.execute(BASE_SQL, {"salao": SALAO, "hotel": HOTEL}).fetchone()
            ocupado = conn.execute(OCUPADO_SQL).fetchone()
        # Sem o Salão Atlântico (apagado pela app), os casos falham pela chave
        # estrangeira e a mensagem do banco diz isso; o 0 só evita quebrar a página.
        base["capacidade"] = base["capacidade"] or 0
        return cls(**base, ocupado=ocupado)

    # ---- pedaços de SQL ----------------------------------------------------
    def nova_jornada(self, dia: date | None = None) -> str:
        d = dia or self.dia
        return (f"INSERT INTO Jornada (cod_jornada, dia, mes, ano) "
                f"VALUES ({self.jornada}, {d.day}, {d.month}, {d.year})")

    def jogo_(self, entradas: int | None = None, salao=SALAO, hotel=HOTEL, arbitro=ARBITRO) -> str:
        if entradas is None:
            entradas = min(100, self.capacidade)
        return ("INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao, cod_hotel, "
                f"cod_jornada, num_arbitro) VALUES ({self.jogo}, {entradas}, {salao}, {hotel}, "
                f"{self.jornada}, {arbitro})")

    def joga(self, jogador: int, cor: str) -> str:
        return (f"INSERT INTO Joga (num_consecutivo, num_associado, cor) "
                f"VALUES ({self.jogo}, {jogador}, '{cor}')")

    def movimento(self) -> str:
        return (f"INSERT INTO Movimento (num_consecutivo, num_ordem, jogada) "
                f"VALUES ({self.jogo}, 1, 'e4')")

    def completo(self, **jogo) -> list[str]:
        """Jornada nova + jogo + Brancas + Pretas + movimento: o caso Controle."""
        return [self.nova_jornada(), self.jogo_(**jogo),
                self.joga(BRANCAS, "Brancas"), self.joga(PRETAS, "Pretas"), self.movimento()]


def _r7(b: Base) -> list[str]:
    o = b.ocupado
    if o is None:
        return []
    return [b.nova_jornada(o["dia"]),
            b.jogo_(entradas=min(100, o["capacidade"]), salao=o["salao"], hotel=o["hotel"]),
            b.joga(BRANCAS, "Brancas"), b.joga(PRETAS, "Pretas"), b.movimento()]


def _r7_texto(b: Base) -> str:
    o = b.ocupado
    if o is None:
        return "Não há nenhum jogo no banco para repetir o salão e o dia. Recarregue o seed."
    return (f"Jogo no {o['nome']} em {o['dia']:%d/%m/%Y}, por uma jornada nova. O salão já tem o "
            f"jogo {o['jogo']} nesse dia, por outra jornada: a regra compara a data, não a jornada.")


@dataclass
class Caso:
    id: str
    regra: str
    titulo: str
    explicacao: Callable[[Base], str]
    comandos: Callable[[Base], list[str]]
    espera: frozenset[str]   # marcadores da recusa esperada (R<n> ou constraint); vazio = deve aceitar
    onde: str                # quem garante a regra


@dataclass
class Tentativa:
    """Um caso montado com os números livres de agora (é o que a página mostra)."""
    id: str
    regra: str
    titulo: str
    explicacao: str
    comandos: list[str]
    onde: str

    @property
    def sql(self) -> str:
        return ";\n".join(self.comandos) + ";" if self.comandos else "-- nada a tentar"


def montar(caso: Caso, base: Base) -> Tentativa:
    return Tentativa(caso.id, caso.regra, caso.titulo, caso.explicacao(base),
                     caso.comandos(base), caso.onde)


CASOS = [
    Caso("controle", "Controle", "Jogo válido",
         lambda b: (f"O jogo {b.jogo} completo, numa jornada nova em {b.dia:%d/%m/%Y} (dia sem jogos), "
                    "sem violar nada. Tem que ser aceito: mostra que as recusas abaixo vêm da regra "
                    "testada, e não de um caso mal montado."),
         lambda b: b.completo(), frozenset(), "—"),
    Caso("r1-um", "R1", "Jogo com um jogador só",
         lambda b: "Só as Brancas entram. A R1 (exatamente dois jogadores) é verificada no COMMIT.",
         lambda b: [b.nova_jornada(), b.jogo_(), b.joga(BRANCAS, "Brancas"), b.movimento()],
         frozenset({"R1"}), "Trigger adiado · Frente 3"),
    Caso("r1-tres", "R1", "Terceiro jogador",
         lambda b: (f"Um terceiro jogador entra no jogo {b.jogo}. Como só existem duas cores, o UNIQUE "
                    "(jogo, cor) também barra; o trigger da R1 barra antes, na hora."),
         lambda b: b.completo()[:4] + [b.joga(103, "Pretas"), b.movimento()],
         frozenset({"R1", "uq_joga_cor"}), "Trigger imediato · Frente 3"),
    Caso("r2", "R2", "Árbitro do mesmo país de um jogador",
         lambda b: "Helena Duarte (Estados Unidos) arbitra Hikaru Nakamura (Estados Unidos).",
         lambda b: [b.nova_jornada(), b.jogo_(arbitro=201), b.joga(104, "Brancas"),
                    b.joga(PRETAS, "Pretas"), b.movimento()],
         frozenset({"R2"}), "Trigger · Frente 4"),
    Caso("r3", "R3", "Participante sem nenhum jogo",
         lambda b: "Um jogador novo é cadastrado sem jogo. A R3 é verificada no COMMIT.",
         lambda b: ["INSERT INTO Participante (num_associado, primeiro_nome, sobrenome, num_pais, "
                    f"nivel_jogo, tipo_participante) VALUES ({b.participante}, 'Novo', 'Jogador', "
                    "1, 5, 'Jogador')"],
         frozenset({"R3"}), "Trigger adiado · Frente 3"),
    Caso("r4", "R4", "Mais entradas que a capacidade",
         lambda b: (f"{b.capacidade + 1} entradas num salão de {b.capacidade} lugares "
                    f"(no limite, {b.capacidade}, é aceito)."),
         lambda b: b.completo(entradas=b.capacidade + 1),
         frozenset({"R4"}), "Trigger · Frente 4"),
    Caso("r5", "R5", "Jogo sem movimento",
         lambda b: "O jogo e os dois jogadores entram, mas nenhum movimento. A R5 é verificada no COMMIT.",
         lambda b: b.completo()[:-1], frozenset({"R5"}), "Trigger adiado · Frente 3"),
    Caso("r6", "R6", "Jogador contra si mesmo",
         lambda b: "Magnus Carlsen de Brancas e de Pretas. A chave primária (jogo, jogador) de Joga já impede.",
         lambda b: [b.nova_jornada(), b.jogo_(), b.joga(BRANCAS, "Brancas"),
                    b.joga(BRANCAS, "Pretas"), b.movimento()],
         frozenset({"R6", "pk_joga"}), "Chave primária de Joga · esquema"),
    Caso("r7", "R7", "Dois jogos no mesmo salão e dia",
         _r7_texto, _r7, frozenset({"R7"}), "Trigger · Frente 4"),
    Caso("salao", "Salão", "Salão sem nenhum jogo",
         lambda b: "Um salão novo, sem jogo. Pelo modelo, todo salão celebra ao menos um jogo (verificado no COMMIT).",
         lambda b: ["INSERT INTO Salao (cod_salao, cod_hotel, nome, capacidade) "
                    f"VALUES ({b.salao_livre}, {HOTEL}, 'Salão de teste {b.salao_livre}', 100)"],
         frozenset({"Salao"}), "Trigger adiado · Frente 3"),
    Caso("tipo-arbitro", "Tipos", "Jogador como árbitro",
         lambda b: "Krikor Mekhitarian, que é jogador, aparece como árbitro do jogo.",
         lambda b: b.completo(arbitro=102), frozenset({"Tipo"}), "Trigger · Frente 4"),
    Caso("tipo-jogador", "Tipos", "Árbitro jogando",
         lambda b: "Olga Volkova, que é árbitra, entra como Pretas.",
         lambda b: [b.nova_jornada(), b.jogo_(), b.joga(BRANCAS, "Brancas"),
                    b.joga(203, "Pretas"), b.movimento()],
         frozenset({"Tipo"}), "Trigger · Frente 4"),
    Caso("cor", "Esquema", "Duas peças da mesma cor",
         lambda b: "Carlsen e Gukesh, os dois de Brancas.",
         lambda b: [b.nova_jornada(), b.jogo_(), b.joga(BRANCAS, "Brancas"),
                    b.joga(PRETAS, "Brancas"), b.movimento()],
         frozenset({"uq_joga_cor", "R1"}), "UNIQUE (jogo, cor) · esquema"),
    Caso("data", "Esquema", "Data que não existe",
         lambda b: "Uma jornada em 31/02/2024.",
         lambda b: [f"INSERT INTO Jornada (cod_jornada, dia, mes, ano) VALUES ({b.jornada}, 31, 2, 2024)"],
         frozenset({"ck_jornada_data_valida", "22008"}), "CHECK em Jornada · esquema"),
]
POR_ID = {c.id: c for c in CASOS}


def _veredito(caso: Caso, resultado: execucao.Resultado) -> tuple[str, str]:
    """(classe CSS, texto) do resultado da tentativa."""
    erro = resultado.erro
    if caso.id == "controle":
        if resultado.ok:
            return "certo", "Aceito, como esperado (e desfeito com ROLLBACK)."
        return "errado", "Recusado, mas devia ser aceito: confira o seed ou os triggers."
    if resultado.ok:
        return "pendente", "Aceito: esta restrição ainda não está no banco. Nada foi gravado (ROLLBACK)."
    marcadores = erro.marcadores | {erro.sqlstate}
    if marcadores & caso.espera:
        return "certo", "Recusado pela regra, como esperado."
    return "outro", "Recusado, mas por outro motivo. Veja a mensagem."


@router.get("/laboratorio", response_class=HTMLResponse)
def pagina(request: Request):
    try:
        base = Base.ler()
    except psycopg.errors.UndefinedTable:
        # Banco vazio (ex.: Neon recém-criado): sem casos, mas com o botão de recarga,
        # que fica nesta página e é o jeito de carregar o esquema e o seed.
        aviso = ("O banco ainda não tem as tabelas. Carregue o esquema e o seed com "
                 "\"Recarregar o seed\", no fim da página.")
        return templates.TemplateResponse(request, "laboratorio.html", {"casos": [], "aviso": aviso})
    casos = [montar(c, base) for c in CASOS]
    return templates.TemplateResponse(request, "laboratorio.html", {"casos": casos, "base": base})


@router.post("/laboratorio/{caso_id}", response_class=HTMLResponse)
def tentar(request: Request, caso_id: str):
    caso = POR_ID.get(caso_id)
    if caso is None:
        raise HTTPException(404, "Caso não encontrado")
    tentativa = montar(caso, Base.ler())
    if not tentativa.comandos:
        return templates.TemplateResponse(
            request, "_resultado_lab.html",
            {"classe": "outro", "texto": tentativa.explicacao, "erro": None, "sql_texto": ""},
        )
    resultado = execucao.rodar([(c, None) for c in tentativa.comandos], desfazer=True)
    classe, texto = _veredito(caso, resultado)
    return templates.TemplateResponse(
        request,
        "_resultado_lab.html",
        {"classe": classe, "texto": texto, "erro": resultado.erro, "sql_texto": resultado.sql_texto},
    )
