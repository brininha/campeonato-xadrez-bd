"""Templates Jinja2 compartilhados pelas rotas da app."""

from datetime import date
from pathlib import Path

from fastapi.templating import Jinja2Templates

PASTA = Path(__file__).parent

templates = Jinja2Templates(directory=PASTA / "templates")


def formatar(valor) -> str:
    """Como um valor aparece numa célula de tabela."""
    if valor is None:
        return "—"
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def rotulo_coluna(nome: str) -> str:
    """'qtd_jogos' -> 'Qtd jogos' (cabeçalho das tabelas das consultas)."""
    return nome.replace("_", " ").capitalize()


templates.env.filters["formatar"] = formatar
templates.env.filters["rotulo_coluna"] = rotulo_coluna
