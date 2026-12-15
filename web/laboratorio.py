"""Laboratório de restrições: um botão por regra, que tenta violá-la.

Cada tentativa roda numa transação que termina SEMPRE em ROLLBACK (modo
"desfazer" de web/execucao.py), então o laboratório nunca altera os dados,
nem na app publicada. Antes do ROLLBACK, SET CONSTRAINTS ALL IMMEDIATE faz
os triggers adiados (R1, R3, R5, salão com jogo) rodarem ali mesmo.

Os casos usam o seed (db/04_seed.sql). Todos partem de um jogo 99 VÁLIDO e
mudam uma coisa só, para que a única regra violada seja a do caso:
  jogo 99: Salão Atlântico (salão 1 do Grand Plaza, capacidade 350),
           jornada 4 (17/11/2024, dia em que esse salão está livre),
           árbitro Rafael Lima (Brasil),
           Brancas: Magnus Carlsen (Noruega), Pretas: Gukesh (Índia),
           um movimento.
"""

from dataclasses import dataclass

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from web import execucao
from web.paginas import templates

router = APIRouter()


def jogo(entradas=100, salao=1, hotel=2, jornada=4, arbitro=202) -> str:
    return ("INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao, cod_hotel, "
            f"cod_jornada, num_arbitro) VALUES (99, {entradas}, {salao}, {hotel}, {jornada}, {arbitro})")


def joga(jogador: int, cor: str) -> str:
    return f"INSERT INTO Joga (num_consecutivo, num_associado, cor) VALUES (99, {jogador}, '{cor}')"


MOVIMENTO = "INSERT INTO Movimento (num_consecutivo, num_ordem, jogada) VALUES (99, 1, 'e4')"
BRANCAS = joga(101, "Brancas")   # Magnus Carlsen, Noruega
PRETAS = joga(106, "Pretas")     # Gukesh Dommaraju, Índia


@dataclass
class Caso:
    id: str
    regra: str
    titulo: str
    explicacao: str
    comandos: list[str]
    espera: frozenset[str]   # marcadores da recusa esperada (R<n> ou constraint); vazio = deve aceitar
    onde: str                # quem garante a regra

    @property
    def sql(self) -> str:
        return ";\n".join(self.comandos) + ";"


CASOS = [
    Caso("controle", "Controle", "Jogo válido",
         "O jogo 99 completo, sem violar nada. Tem que ser aceito: mostra que as recusas "
         "abaixo vêm da regra testada, e não de um caso mal montado.",
         [jogo(), BRANCAS, PRETAS, MOVIMENTO], frozenset(), "—"),
    Caso("r1-um", "R1", "Jogo com um jogador só",
         "Só as Brancas entram. A R1 (exatamente dois jogadores) é verificada no COMMIT.",
         [jogo(), BRANCAS, MOVIMENTO], frozenset({"R1"}), "Trigger adiado · Frente 3"),
    Caso("r1-tres", "R1", "Terceiro jogador",
         "Um terceiro jogador entra no jogo 99. Como só existem duas cores, o UNIQUE (jogo, cor) "
         "também barra; o trigger da R1 barra antes, na hora.",
         [jogo(), BRANCAS, PRETAS, joga(103, "Pretas"), MOVIMENTO],
         frozenset({"R1", "uq_joga_cor"}), "Trigger imediato · Frente 3"),
    Caso("r2", "R2", "Árbitro do mesmo país de um jogador",
         "Helena Duarte (Estados Unidos) arbitra Hikaru Nakamura (Estados Unidos).",
         [jogo(arbitro=201), joga(104, "Brancas"), PRETAS, MOVIMENTO],
         frozenset({"R2"}), "Trigger · Frente 4"),
    Caso("r3", "R3", "Participante sem nenhum jogo",
         "Um jogador novo é cadastrado sem jogo. A R3 é verificada no COMMIT.",
         ["INSERT INTO Participante (num_associado, primeiro_nome, sobrenome, num_pais, "
          "nivel_jogo, tipo_participante) VALUES (999, 'Novo', 'Jogador', 1, 5, 'Jogador')"],
         frozenset({"R3"}), "Trigger adiado · Frente 3"),
    Caso("r4", "R4", "Mais entradas que a capacidade",
         "351 entradas num salão de 350 lugares (no limite, 350, é aceito).",
         [jogo(entradas=351), BRANCAS, PRETAS, MOVIMENTO],
         frozenset({"R4"}), "Trigger · Frente 4"),
    Caso("r5", "R5", "Jogo sem movimento",
         "O jogo e os dois jogadores entram, mas nenhum movimento. A R5 é verificada no COMMIT.",
         [jogo(), BRANCAS, PRETAS], frozenset({"R5"}), "Trigger adiado · Frente 3"),
    Caso("r6", "R6", "Jogador contra si mesmo",
         "Magnus Carlsen de Brancas e de Pretas. A chave primária (jogo, jogador) de Joga já impede.",
         [jogo(), BRANCAS, joga(101, "Pretas"), MOVIMENTO],
         frozenset({"R6", "pk_joga"}), "Chave primária de Joga · esquema"),
    Caso("r7", "R7", "Dois jogos no mesmo salão e dia",
         "Jogo no Salão Rei em 16/11, pela jornada 3. O salão já tem o jogo 4 nesse dia, pela "
         "jornada 2: as duas jornadas caem na mesma data.",
         [jogo(salao=1, hotel=1, jornada=3), BRANCAS, PRETAS, MOVIMENTO],
         frozenset({"R7"}), "Trigger · Frente 4"),
    Caso("salao", "Salão", "Salão sem nenhum jogo",
         "Um salão novo, sem jogo. Pelo modelo, todo salão celebra ao menos um jogo (verificado no COMMIT).",
         ["INSERT INTO Salao (cod_salao, cod_hotel, nome, capacidade) VALUES (3, 2, 'Salão Ipanema', 100)"],
         frozenset({"Salao"}), "Trigger adiado · Frente 3"),
    Caso("tipo-arbitro", "Tipos", "Jogador como árbitro",
         "Krikor Mekhitarian, que é jogador, aparece como árbitro do jogo.",
         [jogo(arbitro=102), BRANCAS, PRETAS, MOVIMENTO], frozenset({"Tipo"}), "Trigger · Frente 4"),
    Caso("tipo-jogador", "Tipos", "Árbitro jogando",
         "Olga Volkova, que é árbitra, entra como Pretas.",
         [jogo(), BRANCAS, joga(203, "Pretas"), MOVIMENTO], frozenset({"Tipo"}), "Trigger · Frente 4"),
    Caso("cor", "Esquema", "Duas peças da mesma cor",
         "Carlsen e Gukesh, os dois de Brancas.",
         [jogo(), BRANCAS, joga(106, "Brancas"), MOVIMENTO],
         frozenset({"uq_joga_cor", "R1"}), "UNIQUE (jogo, cor) · esquema"),
    Caso("data", "Esquema", "Data que não existe",
         "Uma jornada em 31/02/2024.",
         ["INSERT INTO Jornada (cod_jornada, dia, mes, ano) VALUES (99, 31, 2, 2024)"],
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
    return templates.TemplateResponse(request, "laboratorio.html", {"casos": CASOS})


@router.post("/laboratorio/{caso_id}", response_class=HTMLResponse)
def tentar(request: Request, caso_id: str):
    caso = POR_ID.get(caso_id)
    if caso is None:
        raise HTTPException(404, "Caso não encontrado")
    resultado = execucao.rodar([(c, None) for c in caso.comandos], desfazer=True)
    classe, texto = _veredito(caso, resultado)
    return templates.TemplateResponse(
        request,
        "_resultado_lab.html",
        {"classe": classe, "texto": texto, "erro": resultado.erro, "sql_texto": resultado.sql_texto},
    )
