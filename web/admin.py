"""Recarregar o seed pela app (útil na app publicada, se alguém bagunçar os dados).

Faz o mesmo que `psql -f db/reset.sql`: apaga o esquema public e roda os
arquivos de db/ na ordem em que o reset.sql os inclui (lida do próprio
reset.sql, então os dois nunca ficam fora de sincronia).

Protegido pela variável de ambiente ADMIN_TOKEN. Sem ela, o botão fica
desligado: localmente, basta `docker-compose down -v && docker-compose up`.
"""

import os
import re
import secrets
from pathlib import Path

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from comum import db
from web.paginas import templates

router = APIRouter()

PASTA_DB = Path(__file__).resolve().parent.parent / "db"
INCLUSAO = re.compile(r"^\\ir\s+(\S+)", re.MULTILINE)


def arquivos_do_reset() -> list[Path]:
    reset = (PASTA_DB / "reset.sql").read_text(encoding="utf-8")
    return [PASTA_DB / nome for nome in INCLUSAO.findall(reset)]


def recriar_banco() -> None:
    # autocommit: cada arquivo controla suas transações (o seed tem BEGIN ... COMMIT).
    # Sem parâmetros, o psycopg aceita vários comandos num execute só.
    with psycopg.connect(db.url_do_banco(), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        for arquivo in arquivos_do_reset():
            conn.execute(arquivo.read_text(encoding="utf-8"))


@router.post("/admin/recarregar", response_class=HTMLResponse)
def recarregar(request: Request, token: str = Form("")):
    esperado = os.environ.get("ADMIN_TOKEN", "")
    if not esperado:
        return _pagina(request, False, "Recarga desligada: o servidor não tem ADMIN_TOKEN definido.", 403)
    if not secrets.compare_digest(token.encode(), esperado.encode()):
        return _pagina(request, False, "Senha de administração incorreta.", 403)
    try:
        recriar_banco()
    except psycopg.Error as erro:
        return _pagina(request, False, "O banco recusou a recarga.", 500, str(erro))
    return _pagina(request, True)


def _pagina(request, ok, mensagem=None, status=200, detalhes=None):
    return templates.TemplateResponse(
        request, "admin.html", {"ok": ok, "mensagem": mensagem, "detalhes": detalhes},
        status_code=status,
    )
