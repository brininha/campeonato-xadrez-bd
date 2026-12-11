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

O esquema está **congelado**: qualquer mudança em `01_schema.sql` vem, no mesmo pull request, com o ajuste do seed, das consultas e dos testes.

## O seed

`04_seed.sql` entra numa transação só, porque as regras de "pelo menos" (R3, salão com jogo, R5) e a R1 são triggers adiados, verificados no `COMMIT` (ver `docs/decisoes.md`). No topo do arquivo estão os **resultados esperados** de cada consulta, que servem de base para os testes da Frente 2:

| Consulta | Resultado esperado (sem filtro) |
|---|---|
| 1 | Hotel Xadrez Real, 4 jogos (de 16/11 a 17/11: empate entre Bispo Branco e Xadrez Real, 2 cada) |
| 2 (X = Brasil) | Anika Sharma (Índia), Helena Duarte (Estados Unidos) |
| 3 | Carlsen, Nepomniachtchi, Caruana, Praggnanandhaa, Leitão |
| 4 | Olga Volkova, Aryan Tari, Rafael Lima |
| 5 | jogos 3, 7, 6, 8, 2, 1, 5, 4 (hotel, data e nome do salão) |
