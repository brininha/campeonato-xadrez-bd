# Decisões de projeto (Parte 3)

Premissas que o enunciado deixa em aberto. Elas vão para o relatório.

1. **SGBD: PostgreSQL 16.** As restrições 1, 3 e 5 só podem ser verificadas depois que o jogo, os dois jogadores e o movimento foram inseridos. O PostgreSQL tem trigger adiado (`DEFERRABLE INITIALLY DEFERRED`), que verifica no `COMMIT`; o MySQL não tem.
2. **Parâmetros X, Y e Z.**
   - X = país: obrigatório na consulta 2 (padrão Brasil); filtro opcional nas consultas 1, 3 e 4.
   - Y = hotel: filtro opcional nas consultas 2, 3 e 5.
   - Z = intervalo de datas nas consultas 1 e 5; data única nas consultas 2 e 3.
   - Consulta 4: filtros extras de campeonato do histórico e "só histórico".
   - Todos os filtros opcionais aceitam `NULL` (= sem filtro).
3. **Consulta 3:** "acomodado" significa hospedado naquele hotel na data do jogo.
4. **Consulta 4:** une o histórico (`Participacao`) com o papel atual (`tipo_participante`).
5. **Nome do salão:** a consulta 5 ordena pelo nome do salão, então `Salao` ganha a coluna `nome`.
6. **Programas em Python, SQL puro, sem ORM.** O enunciado aceita Java, Python ou C. O menu e a app (FastAPI) usam o mesmo módulo `comum/db.py` (psycopg 3).
7. **Seed numa transação só.** As regras de "pelo menos" (R3: todo participante em um jogo; todo salão com um jogo; R5) e a R1 são triggers adiados. Participantes, salões e jogos precisam entrar no mesmo `BEGIN ... COMMIT`; se fossem em transações separadas, a primeira já falharia no `COMMIT`. O mesmo vale para quem cadastrar um participante novo: ele entra junto com o primeiro jogo.
8. **Hospedagem com datas inclusivas.** Quem fica de 14 a 16 está hospedado nos dias 14, 15 e 16 (`data BETWEEN dt_inicio AND dt_fim`).
9. **Laboratório sempre com `ROLLBACK`.** Na app, cada tentativa de violar uma restrição roda numa transação que termina em `ROLLBACK`, depois de `SET CONSTRAINTS ALL IMMEDIATE` (que força os triggers adiados a rodarem antes do fim). Assim a recusa aparece e os dados nunca mudam, nem na app publicada.
10. **Decisões das partes 1 e 2 mantidas:** especialização em tabela única, Jornada como entidade, Salão como entidade fraca, catálogo de meios de transmissão, Salão (1,n) em Celebra.

## Onde cada regra mora

Toda regra mora no banco. As consultas são funções SQL (`consulta_1` a `consulta_5`) e as restrições são triggers. O menu e a app só chamam essas funções.

## Ambientes

- **Desenvolvimento:** banco local de cada integrante (Docker ou PostgreSQL instalado), recriado à vontade com `db/reset.sql`.
- **Nuvem (Neon):** banco compartilhado, recriado só a partir da `main`. Serve à app publicada e ao vídeo.
- **App publicada (Render):** URL pública ligada ao banco da nuvem.
- Os programas leem o endereço do banco da variável `DATABASE_URL`. Senhas nunca vão para o repositório.
