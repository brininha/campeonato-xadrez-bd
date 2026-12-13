"""Menu no terminal: roda as 5 consultas do enunciado com os parâmetros X, Y e Z.

Rodar da raiz do repositório:
    python -m cli.menu

O banco vem da variável DATABASE_URL (veja .env.example). As consultas são
funções SQL criadas em db/03_consultas.sql; o menu só pede os parâmetros,
chama a função e mostra o resultado como tabela.

Parâmetros (premissas do grupo, ver docs/decisoes.md):
    X = país               consultas 1, 2, 3 e 4 (na 2 é obrigatória)
    Y = hotel              consultas 2, 3 e 5
    Z = intervalo de datas consultas 1 e 5; data única nas consultas 2 e 3
    Extra na consulta 4: campeonato do histórico e flag "só histórico"

Todos os filtros são opcionais: Enter = sem filtro (NULL).
"""

import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

# Permite também "python cli/menu.py": põe a raiz do repositório no caminho
# de importação para achar o módulo comum/.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg  # noqa: E402
from psycopg import errors  # noqa: E402

from comum import db  # noqa: E402

PAIS_PADRAO = "Brasil"


# ----------------------------------------------------------------------------
# Leitura dos parâmetros
# ----------------------------------------------------------------------------

def perguntar(texto: str) -> str:
    return input(texto).strip()


def ler_data(rotulo: str) -> date | None:
    """Lê uma data em dd/mm/aaaa (ou aaaa-mm-dd). Enter = sem filtro (None)."""
    while True:
        texto = perguntar(f"  {rotulo} (dd/mm/aaaa, Enter = sem filtro): ")
        if not texto:
            return None
        for formato in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(texto, formato).date()
            except ValueError:
                pass
        print("  Data inválida. Exemplo: 16/11/2024.")


def ler_intervalo() -> tuple[date | None, date | None]:
    """Z: intervalo de datas. Qualquer ponta pode ficar em branco."""
    print("Z = intervalo de datas")
    while True:
        inicio = ler_data("Data inicial")
        fim = ler_data("Data final")
        if inicio and fim and inicio > fim:
            print("  A data inicial é depois da final. Tente de novo.")
            continue
        return inicio, fim


def sem_acento(texto: str) -> str:
    """'Rússia' -> 'russia', para aceitar o nome digitado sem acento."""
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").casefold()


def ler_pais() -> str:
    """X: país. Mostra os países do banco e devolve o nome como está gravado."""
    paises = [linha["nome"] for linha in db.consultar("SELECT nome FROM Pais ORDER BY nome")]
    print("X = país. Disponíveis:", ", ".join(paises))
    while True:
        texto = perguntar(f"  País (Enter = {PAIS_PADRAO}): ") or PAIS_PADRAO
        for pais in paises:
            if sem_acento(pais) == sem_acento(texto):
                return pais
        print("  País não encontrado. Use um dos nomes da lista.")


def ler_hotel() -> int | None:
    """Y: hotel. Mostra os hotéis do banco. Enter = todos (None)."""
    hoteis = db.consultar("SELECT cod_hotel, nome FROM Hotel ORDER BY cod_hotel")
    print("Y = hotel")
    for h in hoteis:
        print(f"  {h['cod_hotel']} - {h['nome']}")
    codigos = {h["cod_hotel"] for h in hoteis}
    while True:
        texto = perguntar("  Código do hotel (Enter = todos): ")
        if not texto:
            return None
        if texto.isdigit() and int(texto) in codigos:
            return int(texto)
        print("  Código inválido. Use um dos números da lista.")


def ler_pais_opcional() -> str | None:
    """Igual a ler_pais, mas Enter = sem filtro (None)."""
    paises = [linha["nome"] for linha in db.consultar("SELECT nome FROM Pais ORDER BY nome")]
    print("X = país (opcional). Disponíveis:", ", ".join(paises))
    while True:
        texto = perguntar("  Filtrar por país (Enter = todos): ")
        if not texto:
            return None
        for pais in paises:
            if sem_acento(pais) == sem_acento(texto):
                return pais
        print("  País não encontrado. Use um dos nomes da lista ou Enter para todos.")


def ler_campeonato() -> int | None:
    """Campeonato do histórico (consulta 4). Enter = todos (None)."""
    campeonatos = db.consultar(
        "SELECT cod_campeonato, nome FROM CampeonatoParticipado ORDER BY cod_campeonato"
    )
    print("  Campeonatos do histórico:")
    for c in campeonatos:
        print(f"    {c['cod_campeonato']} - {c['nome']}")
    codigos = {c["cod_campeonato"] for c in campeonatos}
    while True:
        texto = perguntar("  Código do campeonato (Enter = todos): ")
        if not texto:
            return None
        if texto.isdigit() and int(texto) in codigos:
            return int(texto)
        print("  Código inválido. Use um dos números da lista.")


def ler_sim_nao(rotulo: str) -> bool:
    """Pergunta sim/não. Enter = não."""
    while True:
        texto = perguntar(f"  {rotulo} (s/n, Enter = n): ").strip().lower()
        if texto in ("", "n", "nao", "não"):
            return False
        if texto in ("s", "sim", "y", "yes"):
            return True
        print("  Responda s ou n.")


# ----------------------------------------------------------------------------
# As 5 consultas: título, função SQL e como pedir os parâmetros
# ----------------------------------------------------------------------------

def params_1():
    inicio, fim = ler_intervalo()
    pais = ler_pais_opcional()
    return inicio, fim, pais


def params_2():
    pais = ler_pais()
    hotel = ler_hotel()
    data = ler_data("Data do jogo")
    return pais, hotel, data


def params_3():
    pais = ler_pais_opcional()
    hotel = ler_hotel()
    data = ler_data("Data do jogo")
    return pais, hotel, data


def params_4():
    pais = ler_pais_opcional()
    campeonato = ler_campeonato()
    so_historico = ler_sim_nao("Considerar só o histórico (sem o papel atual)?")
    return pais, campeonato, so_historico


def params_5():
    hotel = ler_hotel()
    inicio, fim = ler_intervalo()
    return hotel, inicio, fim


CONSULTAS = {
    "1": ("Hotel onde mais jogos foram realizados, e quantos", "consulta_1", params_1),
    "2": ("Árbitros (nome e país) de jogos com jogadores do país X", "consulta_2", params_2),
    "3": ("Jogadores que só jogaram em hotéis onde estavam hospedados", "consulta_3", params_3),
    "4": ("Participantes que já foram jogadores e árbitros", "consulta_4", params_4),
    "5": ("Programação dos jogos por hotel, data e salão", "consulta_5", params_5),
}


# ----------------------------------------------------------------------------
# Exibição
# ----------------------------------------------------------------------------

def formatar(valor) -> str:
    if valor is None:
        return "-"
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def imprimir_tabela(linhas: list[dict]) -> None:
    if not linhas:
        print("\nNenhum resultado.")
        return
    colunas = list(linhas[0].keys())
    celulas = [[formatar(linha[c]) for c in colunas] for linha in linhas]
    larguras = [max(len(c), *(len(l[i]) for l in celulas)) for i, c in enumerate(colunas)]

    def linha_formatada(valores):
        return " | ".join(v.ljust(larguras[i]) for i, v in enumerate(valores))

    print()
    print(linha_formatada(colunas))
    print("-+-".join("-" * largura for largura in larguras))
    for valores in celulas:
        print(linha_formatada(valores))
    print(f"({len(linhas)} linha{'s' if len(linhas) != 1 else ''})")


def descrever_chamada(funcao: str, args: tuple) -> str:
    """Ex.: consulta_5(1, NULL, '2024-11-16'). Só para mostrar ao usuário."""
    partes = []
    for a in args:
        if a is None:
            partes.append("NULL")
        elif isinstance(a, (str, date)):
            partes.append(f"'{a}'")
        else:
            partes.append(str(a))
    return f"{funcao}({', '.join(partes)})"


# ----------------------------------------------------------------------------
# Laço principal
# ----------------------------------------------------------------------------

def rodar_consulta(opcao: str) -> None:
    titulo, funcao, pedir_params = CONSULTAS[opcao]
    print(f"\n== Consulta {opcao}: {titulo} ==")
    try:
        args = pedir_params()
        print(f"\nExecutando: SELECT * FROM {descrever_chamada(funcao, args)};")
        imprimir_tabela(db.chamar_funcao(funcao, *args))
    except psycopg.OperationalError as erro:
        print("\nNão foi possível conectar ao banco.")
        print("Confira se o PostgreSQL está rodando e se DATABASE_URL está certa.")
        print(f"Detalhe: {str(erro).strip().splitlines()[0]}")
    except errors.UndefinedFunction:
        print(f"\nA função {funcao} ainda não existe no banco.")
        print("Ela é criada em db/03_consultas.sql (Frente 2). Depois que ela entrar,")
        print("recrie o banco com: psql -d xadrez -f db/reset.sql")
    except psycopg.Error as erro:
        print(f"\nErro do banco: {str(erro).strip()}")


def mostrar_menu() -> None:
    print("\n==============================================")
    print(" Campeonato Mundial de Xadrez - Consultas")
    print("==============================================")
    for numero, (titulo, _, _) in CONSULTAS.items():
        print(f" {numero}. {titulo}")
    print(" 0. Sair")


def main() -> None:
    try:
        while True:
            mostrar_menu()
            opcao = perguntar("Escolha uma opção: ")
            if opcao == "0":
                break
            if opcao in CONSULTAS:
                rodar_consulta(opcao)
                perguntar("\nEnter para voltar ao menu...")
            else:
                print("Opção inválida.")
    except (KeyboardInterrupt, EOFError):
        print()
    print("Até mais!")


if __name__ == "__main__":
    main()
