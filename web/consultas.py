"""Página das 5 consultas, com campos para X (país), Y (hotel) e Z (datas).

A app só chama as funções consulta_1 … consulta_5 que a Frente 2 escreve em
db/03_consultas.sql; o SQL das consultas mora no banco. Campo vazio = NULL =
sem filtro. Os parâmetros seguem as assinaturas da Frente 2 (as mesmas do
menu no terminal):
  consulta_1(p_ini, p_fim, p_pais)            Z e X opcionais
  consulta_2(p_pais, p_hotel, p_data)         X obrigatório; Y e data opcionais
  consulta_3(p_pais, p_hotel, p_data)         todos opcionais
  consulta_4(p_pais, p_campeonato, p_so_historico)
  consulta_5(p_hotel, p_ini, p_fim)           Y e Z opcionais
"""

from dataclasses import dataclass
from datetime import date

import psycopg
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from psycopg import errors, sql
from psycopg.rows import dict_row

from comum import db
from web.erros import explicar
from web.paginas import templates

router = APIRouter()


@dataclass
class Consulta:
    numero: int
    titulo: str
    explicacao: str
    # Na ordem da função. "pais" = X obrigatório; "pais_opc" = X opcional;
    # "hotel" = Y; "ini"/"fim" = Z; "data" = um dia; "campeonato"; "so_historico".
    parametros: tuple[str, ...]


CONSULTAS = [
    Consulta(1, "Hotel onde mais jogos foram realizados, e quantos",
             "Conta os jogos por hotel e devolve o primeiro lugar; em caso de empate, todos os empatados. "
             "O país X, opcional, conta só jogos com jogador daquele país.",
             ("ini", "fim", "pais_opc")),
    Consulta(2, "Árbitros de jogos com jogadores do país X",
             "Nome e país de cada árbitro que arbitrou ao menos um jogo com jogador do país X, sem repetir. "
             "Hotel e dia, opcionais, restringem os jogos considerados.",
             ("pais", "hotel", "data")),
    Consulta(3, "Jogadores que só jogaram em hotéis onde estavam hospedados",
             "Divisão relacional: não pode existir jogo do jogador num hotel onde ele não estava hospedado no dia.",
             ("pais_opc", "hotel", "data")),
    Consulta(4, "Participantes que já foram jogadores e árbitros",
             "Junta o histórico de participação com o papel atual e fica com quem teve os dois papéis.",
             ("pais_opc", "campeonato", "so_historico")),
    Consulta(5, "Programação dos jogos",
             "Jogos ordenados por hotel, data e salão, com filtros opcionais de hotel (Y) e período (Z).",
             ("hotel", "ini", "fim")),
]
POR_NUMERO = {c.numero: c for c in CONSULTAS}


def _data(texto: str) -> date | None:
    return date.fromisoformat(texto) if texto else None


@router.get("/consultas", response_class=HTMLResponse)
def pagina(request: Request):
    return templates.TemplateResponse(
        request,
        "consultas.html",
        {
            "consultas": CONSULTAS,
            "paises": db.consultar("SELECT nome FROM Pais ORDER BY nome"),
            "hoteis": db.consultar("SELECT cod_hotel, nome FROM Hotel ORDER BY nome"),
            "campeonatos": db.consultar(
                "SELECT cod_campeonato, nome FROM CampeonatoParticipado ORDER BY cod_campeonato"),
        },
    )


@router.get("/consultas/{numero}", response_class=HTMLResponse)
def resultado(request: Request, numero: int, pais: str = "", pais_opc: str = "",
              hotel: str = "", ini: str = "", fim: str = "", data: str = "",
              campeonato: str = "", so_historico: str = ""):
    """Pedaço de página (HTMX): roda a consulta e devolve a tabela."""
    consulta = POR_NUMERO.get(numero)
    if consulta is None:
        raise HTTPException(404, "Consulta não encontrada")

    contexto = {"chamada": None, "linhas": None, "erro": None, "aviso": None}
    try:
        valores = {
            "pais": pais.strip() or None,
            "pais_opc": pais_opc.strip() or None,
            "hotel": int(hotel) if hotel else None,
            "ini": _data(ini),
            "fim": _data(fim),
            "data": _data(data),
            "campeonato": int(campeonato) if campeonato else None,
            "so_historico": bool(so_historico),  # caixa marcada = "on"
        }
    except ValueError:
        contexto["aviso"] = "Valor inválido num dos campos."
        return templates.TemplateResponse(request, "_resultado_consulta.html", contexto)
    if valores["ini"] and valores["fim"] and valores["ini"] > valores["fim"]:
        contexto["aviso"] = "A data inicial é depois da final."
        return templates.TemplateResponse(request, "_resultado_consulta.html", contexto)

    args = [valores[p] for p in consulta.parametros]
    comando = sql.SQL("SELECT * FROM {}({})").format(
        sql.SQL(f"consulta_{numero}"),  # numero é int e está em POR_NUMERO
        sql.SQL(", ").join(sql.Placeholder() * len(args)),
    )
    with psycopg.connect(db.url_do_banco(), row_factory=dict_row) as conn:
        contexto["chamada"] = psycopg.ClientCursor(conn).mogrify(comando, args) + ";"
        try:
            contexto["linhas"] = conn.execute(comando, args).fetchall()
        except errors.UndefinedFunction:
            contexto["aviso"] = (f"A função consulta_{numero} ainda não existe no banco. "
                                 "Ela é criada em db/03_consultas.sql (Frente 2).")
        except psycopg.Error as erro:
            contexto["erro"] = explicar(erro)
    return templates.TemplateResponse(request, "_resultado_consulta.html", contexto)
