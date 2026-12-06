# db/

Todo o SQL do banco. Os arquivos rodam nesta ordem (é o que o `reset.sql` faz):

| Arquivo | Conteúdo | Frente |
|---|---|---|
| `01_schema.sql` | tabelas, chaves e `CHECK` | 1 |
| `02_restricoes.sql` | funções de trigger e triggers (R1 a R7 e extras) | 3 e 4 |
| `03_consultas.sql` | `consulta_1` … `consulta_5` como funções | 2 |
| `04_seed.sql` | dados de teste (cobrem todas as consultas e restrições) | 1 |
| `05_seed_demo.sql` | dados extras para a demonstração da app (opcional) | 5 |
| `reset.sql` | apaga o esquema `public` e roda tudo acima | 1 |

```bash
psql -d xadrez -f db/reset.sql
```

**Atenção:** o `reset.sql` apaga todos os dados do banco em que rodar. Use no seu banco local; o banco da nuvem só é recriado a partir da `main`.

Hoje `01_schema.sql` e `04_seed.sql` são os scripts corrigidos da Parte 2, para todas já terem um banco funcionando. O esquema congela na segunda, 07/12.
