# Commit Mate ♟️

Banco de dados do campeonato mundial de xadrez organizado pelo clube **Gênios Nerds da EACH-USP**. Trabalho semestral da disciplina de Banco de Dados I da graduação.

> 🚧 Em desenvolvimento.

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
  05_seed_demo.sql     dados extras da demonstração (opcional)
  reset.sql            apaga e recria tudo na ordem certa
comum/db.py            conexão com o banco, usada pelo menu e pela app
cli/menu.py            menu no terminal
web/                   aplicação web (FastAPI + Jinja2 + HTMX)
tests/                 testes das consultas e restrições
docs/                  diagramas e decisões
docker/                inicialização do banco no Docker
docker-compose.yml     banco + aplicação
```

Cada pasta tem um `README.md` explicando o que vai nela.

## Como rodar

### Com Docker (mais fácil)

```bash
docker compose up --build
```

Sobe o PostgreSQL 16, roda `db/reset.sql` e abre a app em <http://localhost:8000>. Para recriar o banco do zero:

```bash
docker compose down -v && docker compose up --build
```

### Sem Docker

Com um PostgreSQL 16 instalado e Python 3.12:

```bash
createdb xadrez
psql -d xadrez -f db/reset.sql

python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://localhost/xadrez

python -m cli.menu                 # menu no terminal
uvicorn web.main:app --reload      # app em http://localhost:8000
pytest                             # testes
```

Os programas leem o endereço do banco da variável de ambiente `DATABASE_URL` (veja `.env.example`). Nunca coloque essa variável real no repositório.

## Como contribuir

Resumo (detalhes em [CONTRIBUTING.md](CONTRIBUTING.md)):

- Uma branch por tarefa, com o prefixo da frente: `f1/seed`, `f3/r1-dois-jogadores`.
- Pull request revisado por alguém de outra frente.
- Merge só com os testes passando.
- Todo trigger levanta erros no formato `R<n>: <mensagem em português>`.

As premissas do projeto (X, Y, Z, interpretação das consultas 3 e 4 etc.) estão em [docs/decisoes.md](docs/decisoes.md).

## Integrantes

Manuela Campos Amorim, Mariana Medeiros Santos, Mikelly Dantas Reis e Sabrina Cristan.
