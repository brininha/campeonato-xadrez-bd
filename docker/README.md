# docker/

`initdb/` é montada em `/docker-entrypoint-initdb.d` no contêiner do PostgreSQL. O `00_reset.sql` chama `db/reset.sql`, então o banco já sobe com esquema, triggers, consultas e seed.

O PostgreSQL só roda essa pasta quando o volume de dados está vazio. Depois de mudar o SQL, recrie o banco de um destes jeitos:

```bash
# recria sem derrubar nada
docker compose exec banco psql -U xadrez -d xadrez -f /db/reset.sql

# ou apaga o volume e sobe de novo
docker compose down -v && docker compose up --build
```
