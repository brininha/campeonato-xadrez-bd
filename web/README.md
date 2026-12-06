# web/

Aplicação web de gestão do campeonato (Frente 5). É o extra do trabalho: não vale nota e não pode atrasar o resto.

- **Stack:** FastAPI + Jinja2 + HTMX + Pico.css, SQL puro pelo `comum/db.py` (sem ORM).
- **Hoje:** página inicial com a programação dos jogos e filtro por hotel (HTMX), e `/saude` para checar a conexão com o banco.
- **Próximos passos:** CRUD das tabelas, assistente "novo jogo" (uma transação com Jogo + 2 Joga + Movimento), página das consultas com X, Y e Z e o laboratório que tenta violar cada restrição.

| Arquivo | O que é |
|---|---|
| `main.py` | rotas e SQL da app |
| `templates/` | páginas Jinja2 (`base.html` é o layout; arquivos com `_` são pedaços trocados pelo HTMX) |
| `static/` | CSS próprio |
| `Dockerfile` | imagem da app usada pelo `docker-compose.yml` |

## Rodar

Com Docker, da raiz do repositório: `docker compose up --build` e abrir <http://localhost:8000>.

Sem Docker, com o banco já criado:

```bash
pip install -r requirements.txt
DATABASE_URL=postgresql://localhost/xadrez uvicorn web.main:app --reload
```
