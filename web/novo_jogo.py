"""Assistente "novo jogo": Jogo + Brancas + Pretas + movimentos, numa transação.

Pelo combinado do grupo, um jogo só existe completo: os triggers adiados R1
(exatamente dois jogadores) e R5 (pelo menos um movimento) são verificados
no COMMIT. Por isso os INSERTs vão todos no mesmo BEGIN ... COMMIT; se
qualquer regra falhar, nada é gravado e a página mostra a recusa e o SQL.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from comum import db
from web import execucao
from web.paginas import templates
from web.tabelas import REF_ARBITRO, REF_JOGADOR, REF_JORNADA, REF_SALAO

router = APIRouter()

INSERIR_JOGO = """
INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao, cod_hotel, cod_jornada, num_arbitro)
VALUES (%s, %s, %s, %s, %s, %s)"""
INSERIR_JOGA = "INSERT INTO Joga (num_consecutivo, num_associado, cor) VALUES (%s, %s, %s)"
INSERIR_MOVIMENTO = """
INSERT INTO Movimento (num_consecutivo, num_ordem, jogada, comentario) VALUES (%s, %s, %s, %s)"""

PROXIMO_NUMERO = "SELECT COALESCE(max(num_consecutivo), 0) + 1 AS n FROM Jogo"


def _opcoes() -> dict[str, list[dict]]:
    return {
        "saloes": db.consultar(REF_SALAO),
        "jornadas": db.consultar(REF_JORNADA),
        "arbitros": db.consultar(REF_ARBITRO),
        "jogadores": db.consultar(REF_JOGADOR),
    }


def _pagina(request: Request, valores: dict, erro=None, sql_texto=None):
    return templates.TemplateResponse(
        request,
        "novo_jogo.html",
        {"v": valores, "erro": erro, "sql_texto": sql_texto, **_opcoes()},
        status_code=400 if erro else 200,
    )


def _movimentos(texto: str) -> list[tuple[str, str | None]]:
    """Uma jogada por linha; comentário opcional depois de '#'.  Ex.: 'e4 # abertura'."""
    lista = []
    for linha in texto.splitlines():
        jogada, _, comentario = linha.partition("#")
        if jogada.strip():
            lista.append((jogada.strip(), comentario.strip() or None))
    return lista


@router.get("/novo-jogo", response_class=HTMLResponse)
def formulario(request: Request):
    return _pagina(request, {"numero": db.consultar(PROXIMO_NUMERO)[0]["n"], "entradas": 0})


@router.post("/novo-jogo", response_class=HTMLResponse)
async def criar(request: Request):
    form = await request.form()
    v = {k: str(form.get(k, "")).strip() for k in
         ("numero", "entradas", "salao", "jornada", "arbitro", "brancas", "pretas", "movimentos")}

    try:
        numero, entradas = int(v["numero"]), int(v["entradas"])
        cod_salao, cod_hotel = (int(p) for p in v["salao"].split("-"))
        jornada, arbitro = int(v["jornada"]), int(v["arbitro"])
        brancas, pretas = int(v["brancas"]), int(v["pretas"])
    except ValueError:
        return _pagina(request, v, erro="Preencha todos os campos do jogo.")

    # A app não confere regra nenhuma: nem "brancas = pretas", nem capacidade,
    # nem país do árbitro. Quem recusa é o banco, e a página mostra o porquê.
    comandos = [
        (INSERIR_JOGO, (numero, entradas, cod_salao, cod_hotel, jornada, arbitro)),
        (INSERIR_JOGA, (numero, brancas, "Brancas")),
        (INSERIR_JOGA, (numero, pretas, "Pretas")),
    ]
    for ordem, (jogada, comentario) in enumerate(_movimentos(v["movimentos"]), start=1):
        comandos.append((INSERIR_MOVIMENTO, (numero, ordem, jogada, comentario)))

    resultado = execucao.rodar(comandos)
    if not resultado.ok:
        return _pagina(request, v, erro=resultado.erro, sql_texto=resultado.sql_texto)
    return RedirectResponse(f"/?criado={numero}", status_code=303)
