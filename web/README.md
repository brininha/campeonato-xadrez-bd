# web/

Aplicação web de gestão do campeonato (Frente 5). É o extra do trabalho: não vale nota e não pode atrasar o resto.

- **Stack:** FastAPI + Jinja2 + HTMX + Pico.css, SQL puro pelo psycopg 3, sem ORM.
- **Princípio:** a app não confere regra nenhuma. Ela manda o SQL, e quem aceita ou recusa é o banco (constraints e triggers). Quando o banco recusa, a página mostra a mensagem (`Rn: ...`) e o SQL exato que foi enviado.

| Arquivo | O que é |
|---|---|
| `main.py` | cria a app, liga as rotas e tem a página inicial (programação dos jogos) |
| `tabelas.py` | descrição das 13 tabelas (colunas, chave primária, opções das chaves estrangeiras) |
| `cadastros.py` | CRUD genérico em cima de `tabelas.py` |
| `novo_jogo.py` | assistente: Jogo + 2 Joga + movimentos num único `BEGIN ... COMMIT` |
| `consultas.py` | página das 5 consultas, chamando `consulta_1` … `consulta_5` |
| `laboratorio.py` | casos que tentam violar cada restrição, sempre com `ROLLBACK` |
| `admin.py` | botão "Recarregar o seed", protegido pela variável `ADMIN_TOKEN` |
| `execucao.py` | roda uma lista de comandos numa transação e guarda o SQL enviado |
| `erros.py` | traduz o erro do PostgreSQL (SQLSTATE, constraint, `Rn:`) para a tela |
| `paginas.py` | templates Jinja2 e filtros de formatação |
| `templates/` | páginas (`base.html` é o layout; arquivos com `_` são pedaços trocados pelo HTMX) |
| `static/` | CSS próprio |
| `Dockerfile` | imagem da app, usada pelo `docker-compose.yml` e pelo Render |

## Transações

`execucao.rodar(comandos)` abre uma transação, roda os comandos e faz `COMMIT`. Os triggers adiados (R1, R3, R5, salão com jogo) são verificados nesse `COMMIT`, então um jogo incompleto é recusado inteiro.

No laboratório, `execucao.rodar(comandos, desfazer=True)` troca o `COMMIT` por `SET CONSTRAINTS ALL IMMEDIATE` seguido de `ROLLBACK`. O `SET CONSTRAINTS` faz os triggers adiados rodarem ali mesmo; o `ROLLBACK` garante que nada fica gravado.

## Casos do laboratório

Todos partem de um jogo novo válido, no Salão Atlântico do Grand Plaza, e mudam uma única coisa. O primeiro caso, "Controle", é esse jogo sem mudança nenhuma e tem que ser aceito. Ele prova que as outras recusas vêm da regra testada.

Os números que poderiam colidir com dados criados pela app são lidos do banco a cada tentativa (classe `Base`): o número do jogo (99, ou o seguinte ao maior), uma jornada nova num dia sem jogos (criada na própria tentativa, para não esbarrar na R7), o próximo número de participante e o próximo código de salão. A R4 usa a capacidade atual do salão, e a R7 repete o salão e o dia do primeiro jogo da programação. Assim, cadastrar jogos pela app não quebra o laboratório. Só apagar ou alterar os registros do seed que os casos usam (Salão Atlântico, Rafael Lima, Carlsen, Gukesh) é que quebra; aí, "Recarregar o seed".

Enquanto uma restrição não está no banco, o caso aparece como "aceito: ainda não está no banco". Quando a Frente 3 ou a Frente 4 sobe o trigger, o mesmo botão passa a mostrar a recusa.

## Rodar

Com Docker, da raiz do repositório:

```bash
docker-compose up --build
```

A app abre em <http://localhost:8000>. Para ligar o botão de recarga:

```bash
ADMIN_TOKEN=uma-senha docker-compose up --build
```

Sem Docker, com o banco já criado:

```bash
pip install -r requirements.txt
DATABASE_URL=postgresql://localhost/xadrez uvicorn web.main:app --reload
```

Para publicar na internet, veja [docs/deploy.md](../docs/deploy.md).
