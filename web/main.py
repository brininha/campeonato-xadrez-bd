"""App web de gestão do campeonato (Frente 5).

FastAPI + Jinja2 + HTMX + Pico.css, SQL puro via comum/db.py.
Rodar localmente:  uvicorn web.main:app --reload

Páginas (cada uma no seu módulo):
  /              programação dos jogos (este arquivo)
  /cadastros     CRUD das 13 tabelas (cadastros.py, tabelas.py)
  /novo-jogo     assistente: jogo + 2 jogadores + movimentos numa transação (novo_jogo.py)
  /consultas     as 5 consultas com X, Y e Z (consultas.py)
  /laboratorio   tenta violar cada restrição, sempre com ROLLBACK (laboratorio.py)
  /admin/...     recarregar o seed, protegido por ADMIN_TOKEN (admin.py)
"""

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from comum import db
from web import admin, cadastros, consultas, laboratorio, novo_jogo
from web.paginas import PASTA, templates

app = FastAPI(title="Commit Mate", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=PASTA / "static"), name="static")
for modulo in (cadastros, novo_jogo, consultas, laboratorio, admin):
    app.include_router(modulo.router)

# Programação dos jogos. A data vem da Jornada (dia, mes, ano).
SQL_JOGOS = """
SELECT j.num_consecutivo                                  AS jogo,
       make_date(jr.ano, jr.mes, jr.dia)                  AS data,
       h.nome                                             AS hotel,
       s.nome                                             AS salao,
       concat_ws(' ', pb.primeiro_nome, pb.sobrenome)     AS brancas,
       paisb.nome                                         AS pais_brancas,
       concat_ws(' ', pp.primeiro_nome, pp.sobrenome)     AS pretas,
       paisp.nome                                         AS pais_pretas,
       concat_ws(' ', a.primeiro_nome, a.sobrenome)       AS arbitro,
       paisa.nome                                         AS pais_arbitro,
       j.qtd_entradas_vendidas                            AS entradas,
       s.capacidade                                       AS capacidade
FROM Jogo j
JOIN Jornada jr      ON jr.cod_jornada = j.cod_jornada
JOIN Salao s         ON s.cod_salao = j.cod_salao AND s.cod_hotel = j.cod_hotel
JOIN Hotel h         ON h.cod_hotel = j.cod_hotel
JOIN Participante a  ON a.num_associado = j.num_arbitro
JOIN Pais paisa      ON paisa.num_pais = a.num_pais
LEFT JOIN Joga jb          ON jb.num_consecutivo = j.num_consecutivo AND jb.cor = 'Brancas'
LEFT JOIN Participante pb  ON pb.num_associado = jb.num_associado
LEFT JOIN Pais paisb       ON paisb.num_pais = pb.num_pais
LEFT JOIN Joga jp          ON jp.num_consecutivo = j.num_consecutivo AND jp.cor = 'Pretas'
LEFT JOIN Participante pp  ON pp.num_associado = jp.num_associado
LEFT JOIN Pais paisp       ON paisp.num_pais = pp.num_pais
WHERE %(hotel)s::int IS NULL OR j.cod_hotel = %(hotel)s::int
ORDER BY data, hotel, salao, jogo
"""

SQL_HOTEIS = "SELECT cod_hotel, nome FROM Hotel ORDER BY nome"


def _hotel(valor: str | None) -> int | None:
    """Converte o filtro de hotel da URL ('' ou ausente = todos)."""
    return int(valor) if valor and valor.isdigit() else None


@app.exception_handler(psycopg.OperationalError)
async def banco_fora_do_ar(request: Request, erro: psycopg.OperationalError):
    return templates.TemplateResponse(
        request, "erro.html", {"mensagem": str(erro)}, status_code=503
    )


@app.exception_handler(psycopg.errors.UndefinedTable)
async def banco_vazio(request: Request, erro: psycopg.errors.UndefinedTable):
    contexto = {
        "titulo": "O banco ainda está vazio.",
        "explicacao": "As tabelas não existem. Carregue o esquema e o seed com "
                      "\"Recarregar o seed\", no fim do Laboratório.",
        "mensagem": str(erro),
    }
    return templates.TemplateResponse(request, "erro.html", contexto, status_code=503)


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request, hotel: str | None = None, criado: str | None = None):
    cod_hotel = _hotel(hotel)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "jogos": db.consultar(SQL_JOGOS, {"hotel": cod_hotel}),
            "hoteis": db.consultar(SQL_HOTEIS),
            "hotel_escolhido": cod_hotel,
            "criado": criado,
        },
    )


@app.get("/jogos", response_class=HTMLResponse)
def tabela_jogos(request: Request, hotel: str | None = None):
    """Só a tabela; o HTMX troca a tabela da página inicial ao mudar o filtro."""
    return templates.TemplateResponse(
        request,
        "_tabela_jogos.html",
        {"jogos": db.consultar(SQL_JOGOS, {"hotel": _hotel(hotel)})},
    )


@app.get("/saude")
def saude():
    """Diz se a app consegue falar com o banco (útil no Docker e no Render)."""
    try:
        db.consultar("SELECT 1")
    except psycopg.OperationalError:
        return JSONResponse({"app": "ok", "banco": "fora do ar"}, status_code=503)
    return {"app": "ok", "banco": "ok"}
