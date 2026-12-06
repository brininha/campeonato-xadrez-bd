# comum/

Código Python usado pelo menu (`cli/`) e pela app (`web/`).

- `db.py`: abre a conexão com o PostgreSQL (psycopg 3) a partir da variável `DATABASE_URL` e roda SQL puro, sem ORM. As regras ficam no banco; aqui só se chamam as funções e se leem as tabelas.
