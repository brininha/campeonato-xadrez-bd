<p align="center">
  <img src="docs/img/banner.svg" alt="Commit Mate: banco de dados do campeonato mundial de xadrez" width="100%">
</p>

# Commit Mate

Banco de dados do campeonato mundial de xadrez organizado pelo clube **Gênios Nerds da EACH-USP**. Trabalho semestral da disciplina de Banco de Dados I da graduação.

**App publicada:** <https://commit-mate.onrender.com> (banco no Neon, app no Render; ver [docs/deploy.md](docs/deploy.md)). Se ficou um tempo sem acesso, a primeira abertura pode levar perto de um minuto.

## Como testar

Três jeitos, do mais simples ao mais completo:

| Jeito | Precisa de | Como |
|---|---|---|
| **1. App publicada** | só um navegador | Abra <https://commit-mate.onrender.com>. |
| **2. Docker, localmente** | Docker e Docker Compose | `git clone` e `docker-compose up --build`; a app abre em <http://localhost:8000>. Veja [Como rodar](#como-rodar). |
| **3. Direto no banco** | PostgreSQL 16 | `createdb xadrez && psql -d xadrez -f db/reset.sql`, depois o psql, o DBeaver ou o menu no terminal (`python -m cli.menu`). |

[![Vídeo: como testar e tour pela app](docs/video/capa.jpg)](docs/video/commit-mate-tour.mp4)

**Vídeo de 3 minutos** ([docs/video/commit-mate-tour.mp4](docs/video/commit-mate-tour.mp4)): os três jeitos de testar, o passo a passo com Docker e um tour pela app com legendas e setas. O guia da app, aba por aba e com prints, está em [docs/uso-da-app.md](docs/uso-da-app.md).

## O que tem aqui

- **Banco em PostgreSQL 16:** 13 tabelas, chaves, `CHECK` e triggers para as regras do campeonato.
- **5 consultas** parametrizadas (X, Y, Z), como funções SQL.
- **7 restrições** do enunciado implementadas no banco, mais as que o modelo exige.
- **Menu no terminal** (Python) para rodar as consultas.
- **Aplicação web** de gestão do campeonato (FastAPI), com cadastro, consultas e um laboratório que tenta violar cada restrição.
- **Testes automáticos** (pytest) para cada consulta e cada restrição, rodando no GitHub Actions.

## Estrutura

```
db/
  01_schema.sql        tabelas, chaves e CHECK
  02_restricoes.sql    funções de trigger e triggers
  03_consultas.sql     consulta_1 … consulta_5
  04_seed.sql          dados de teste
  05_seed_demo.sql     dados extras da demonstração (vazio de propósito)
  reset.sql            apaga e recria tudo na ordem certa
comum/db.py            conexão com o banco, usada pelo menu e pela app
cli/menu.py            menu no terminal
web/                   aplicação web (FastAPI + Jinja2 + HTMX)
tests/                 testes das consultas e restrições
docs/                  diagramas, decisões e deploy
docker/                inicialização do banco no Docker
docker-compose.yml     banco + aplicação
render.yaml            publicação da app no Render
```

Cada pasta tem um `README.md` explicando o que vai nela.

## Como rodar

### Com Docker (3 comandos)

```bash
git clone https://github.com/brininha/campeonato-xadrez-bd.git && cd campeonato-xadrez-bd
docker-compose up --build
```

Esses comandos sobem o PostgreSQL 16, rodam `db/reset.sql` e abrem a app em <http://localhost:8000>. Com o Docker Compose v2, escreva `docker compose`, com espaço.

Para o menu no terminal, abra outro terminal na pasta do projeto:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m cli.menu
```

Para recriar o banco do zero (por exemplo, depois de mudar algum `.sql`):

```bash
docker-compose down -v && docker-compose up --build
```

### Sem Docker

Com um PostgreSQL 16 instalado e Python 3.12:

```bash
createdb xadrez && psql -d xadrez -f db/reset.sql
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://localhost/xadrez
```

Depois disso:

```bash
python -m cli.menu                 # menu no terminal
uvicorn web.main:app --reload      # app em http://localhost:8000
pytest                             # testes
```

Os programas leem o endereço do banco da variável de ambiente `DATABASE_URL` (veja `.env.example`). Nunca coloque essa variável real no repositório.

## A aplicação web

| Página | O que faz |
|---|---|
| **Jogos** (`/`) | Programação dos jogos, com filtro por hotel. |
| **Novo jogo** | Assistente que grava o jogo, as Brancas, as Pretas e os movimentos numa transação só. Se o banco recusar, mostra a regra (`Rn: ...`) e o SQL enviado. |
| **Cadastros** | Listar, incluir, editar e apagar nas 13 tabelas. Toda recusa do banco aparece na tela. |
| **Consultas** | As 5 consultas, com campos para X, Y e Z. Mostra a chamada SQL feita. |
| **Laboratório** | Um botão por restrição, que tenta violá-la e mostra a recusa e o SQL. Cada tentativa termina em `ROLLBACK`, então nada é gravado. |

A app não reimplementa nenhuma regra. Quem aceita ou recusa os dados é o banco; a app só mostra o resultado.

## Premissas

Detalhes em [docs/decisoes.md](docs/decisoes.md).

- **X** = país: obrigatório na consulta 2 (padrão Brasil) e filtro opcional nas consultas 1, 3 e 4.
- **Y** = hotel: filtro opcional nas consultas 2, 3 e 5.
- **Z** = intervalo de datas nas consultas 1 e 5; nas consultas 2 e 3, um dia só.
- A consulta 4 também filtra por campeonato do histórico e pode considerar só o histórico.
- Campo vazio = `NULL` = sem filtro.
- Hospedagem com datas inclusivas.
- Na consulta 3, "acomodado" significa hospedado naquele hotel na data do jogo.
- A consulta 4 junta o histórico de participação com o papel atual.

## Como contribuir

Resumo (detalhes em [CONTRIBUTING.md](CONTRIBUTING.md)):

- Uma branch por tarefa, com o prefixo da frente: `f1/seed`, `f3/r1-dois-jogadores`.
- Pull request revisado por alguém de outra frente.
- Merge só com os testes passando.
- Todo trigger levanta erros no formato `R<n>: <mensagem em português>`.

## Integrantes

Manuela Campos Amorim, Mariana Medeiros Santos, Mikelly Dantas Reis e Sabrina Cristan.
