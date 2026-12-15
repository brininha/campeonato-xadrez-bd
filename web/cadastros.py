"""CRUD genérico: listar, criar, editar e apagar nas 13 tabelas.

O SQL é montado com psycopg.sql (nomes de tabela e coluna como
identificadores escapados, valores como parâmetros), a partir da descrição
em web/tabelas.py. Toda gravação passa por web/execucao.py, numa transação;
se o banco recusar (constraint ou trigger), a página mostra o erro e o SQL.
"""

from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from psycopg import sql

from comum import db
from web import execucao
from web.paginas import templates
from web.tabelas import TABELAS, Campo, Tabela

router = APIRouter(prefix="/cadastros")


class CampoInvalido(ValueError):
    pass


# ---------------------------------------------------------------- utilidades

def _tabela(nome: str) -> Tabela:
    if nome not in TABELAS:
        raise HTTPException(404, "Tabela não encontrada")
    return TABELAS[nome]


def _ident(nome: str) -> sql.Identifier:
    # As tabelas foram criadas sem aspas, então no banco o nome é minúsculo.
    return sql.Identifier(nome.lower())


def _opcoes(tabela: Tabela) -> dict[str, list[dict]]:
    return {c.nome: db.consultar(c.ref) for c in tabela.campos if c.tipo == "ref"}


def _valor_form(linha: dict, campo: Campo) -> str:
    """Valor de uma linha do banco como texto de formulário."""
    partes = [linha.get(c) for c in campo.colunas]
    if all(p is None for p in partes):
        return ""
    if isinstance(partes[0], date):
        return partes[0].isoformat()
    return "-".join(str(p) for p in partes)


def _chave(linha: dict, tabela: Tabela) -> str:
    return "~".join(str(linha[c]) for c in tabela.colunas_pk)


def _ler_chave(chave: str, tabela: Tabela) -> list[int]:
    partes = chave.split("~")
    if len(partes) != len(tabela.colunas_pk) or not all(p.lstrip("-").isdigit() for p in partes):
        raise HTTPException(404, "Registro não encontrado")
    return [int(p) for p in partes]


def _converter(campo: Campo, bruto: str) -> list:
    """Texto do formulário -> valores das colunas do banco."""
    if bruto == "":
        if campo.obrigatorio:
            raise CampoInvalido(f"Preencha o campo “{campo.rotulo}”.")
        return [None] * len(campo.colunas)
    try:
        if campo.tipo == "int":
            return [int(bruto)]
        if campo.tipo == "data":
            return [date.fromisoformat(bruto)]
        if campo.tipo == "ref":
            partes = [int(p) for p in bruto.split("-")]
            if len(partes) != len(campo.colunas):
                raise ValueError
            return partes
    except ValueError:
        raise CampoInvalido(f"Valor inválido em “{campo.rotulo}”.") from None
    return [bruto]


async def _ler_form(request: Request, tabela: Tabela) -> tuple[dict[str, str], list]:
    form = await request.form()
    textos = {c.nome: str(form.get(c.nome, "")).strip() for c in tabela.campos}
    valores = []
    for campo in tabela.campos:
        valores.extend(_converter(campo, textos[campo.nome]))
    return textos, valores


def _onde_pk(tabela: Tabela) -> sql.Composed:
    return sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(sql.Identifier(c)) for c in tabela.colunas_pk
    )


# ------------------------------------------------------------------- páginas

@router.get("", response_class=HTMLResponse)
def indice(request: Request):
    contagens = {}
    for chave, tabela in TABELAS.items():
        consulta = sql.SQL("SELECT count(*) AS n FROM {}").format(_ident(tabela.nome))
        contagens[chave] = db.consultar(consulta)[0]["n"]
    return templates.TemplateResponse(
        request, "cadastros.html", {"tabelas": TABELAS, "contagens": contagens}
    )


def _lista(request: Request, nome: str, erro=None, sql_texto=None, ok=None):
    tabela = _tabela(nome)
    consulta = sql.SQL("SELECT {} FROM {} ORDER BY {}").format(
        sql.SQL(", ").join(map(sql.Identifier, tabela.colunas)),
        _ident(tabela.nome),
        sql.SQL(tabela.ordem),  # texto fixo de web/tabelas.py, não vem do usuário
    )
    linhas = db.consultar(consulta)
    # Para chaves estrangeiras, mostra o rótulo (nome do país etc.) em vez do código.
    rotulos = {
        campo: {o["valor"]: o["rotulo"] for o in opcoes}
        for campo, opcoes in _opcoes(tabela).items()
    }
    return templates.TemplateResponse(
        request,
        "cadastro_lista.html",
        {
            "nome": nome, "tabela": tabela, "linhas": linhas, "rotulos": rotulos,
            "valor_form": _valor_form, "chave": _chave,
            "erro": erro, "sql_texto": sql_texto, "ok": ok,
        },
        status_code=400 if erro else 200,
    )


@router.get("/{nome}", response_class=HTMLResponse)
def lista(request: Request, nome: str, ok: str | None = None):
    return _lista(request, nome, ok=ok)


def _form(request: Request, nome: str, valores: dict, chave: str | None = None,
          erro=None, sql_texto=None):
    tabela = _tabela(nome)
    return templates.TemplateResponse(
        request,
        "cadastro_form.html",
        {
            "nome": nome, "tabela": tabela, "valores": valores, "chave": chave,
            "opcoes": _opcoes(tabela), "erro": erro, "sql_texto": sql_texto,
        },
        status_code=400 if erro else 200,
    )


def _sucesso(nome: str, mensagem: str) -> RedirectResponse:
    return RedirectResponse(f"/cadastros/{nome}?ok={quote(mensagem)}", status_code=303)


@router.get("/{nome}/novo", response_class=HTMLResponse)
def novo(request: Request, nome: str):
    tabela = _tabela(nome)
    if tabela.criar_em:
        return RedirectResponse(tabela.criar_em, status_code=303)
    return _form(request, nome, {})


@router.post("/{nome}/novo", response_class=HTMLResponse)
async def criar(request: Request, nome: str):
    tabela = _tabela(nome)
    try:
        textos, valores = await _ler_form(request, tabela)
    except CampoInvalido as e:
        return _form(request, nome, dict(await request.form()), erro=str(e))
    comando = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        _ident(tabela.nome),
        sql.SQL(", ").join(map(sql.Identifier, tabela.colunas)),
        sql.SQL(", ").join(sql.Placeholder() * len(valores)),
    )
    resultado = execucao.rodar([(comando, valores)])
    if not resultado.ok:
        return _form(request, nome, textos, erro=resultado.erro, sql_texto=resultado.sql_texto)
    return _sucesso(nome, "Registro incluído.")


@router.get("/{nome}/{chave}/editar", response_class=HTMLResponse)
def editar(request: Request, nome: str, chave: str):
    tabela = _tabela(nome)
    consulta = sql.SQL("SELECT {} FROM {} WHERE {}").format(
        sql.SQL(", ").join(map(sql.Identifier, tabela.colunas)),
        _ident(tabela.nome),
        _onde_pk(tabela),
    )
    linhas = db.consultar(consulta, _ler_chave(chave, tabela))
    if not linhas:
        raise HTTPException(404, "Registro não encontrado")
    valores = {c.nome: _valor_form(linhas[0], c) for c in tabela.campos}
    return _form(request, nome, valores, chave=chave)


@router.post("/{nome}/{chave}/editar", response_class=HTMLResponse)
async def salvar(request: Request, nome: str, chave: str):
    tabela = _tabela(nome)
    pk = _ler_chave(chave, tabela)
    try:
        textos, valores = await _ler_form(request, tabela)
    except CampoInvalido as e:
        return _form(request, nome, dict(await request.form()), chave=chave, erro=str(e))
    comando = sql.SQL("UPDATE {} SET {} WHERE {}").format(
        _ident(tabela.nome),
        sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(c)) for c in tabela.colunas),
        _onde_pk(tabela),
    )
    resultado = execucao.rodar([(comando, valores + pk)])
    if not resultado.ok:
        return _form(request, nome, textos, chave=chave, erro=resultado.erro,
                     sql_texto=resultado.sql_texto)
    return _sucesso(nome, "Alteração salva.")


@router.post("/{nome}/{chave}/apagar", response_class=HTMLResponse)
def apagar(request: Request, nome: str, chave: str):
    tabela = _tabela(nome)
    comando = sql.SQL("DELETE FROM {} WHERE {}").format(_ident(tabela.nome), _onde_pk(tabela))
    resultado = execucao.rodar([(comando, _ler_chave(chave, tabela))])
    if not resultado.ok:
        return _lista(request, nome, erro=resultado.erro, sql_texto=resultado.sql_texto)
    return _sucesso(nome, "Registro apagado.")
