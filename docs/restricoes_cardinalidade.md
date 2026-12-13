# Restrições de cardinalidade (Frente 3)

Regras de "exatamente" e "pelo menos" que vão para o relatório. O código fica no bloco **FRENTE 3** de `db/02_restricoes.sql` e os testes em `tests/test_r1_*.py`, `tests/test_r3_*.py`, `tests/test_r5_*.py` e `tests/test_salao_jogo.py`.

| Regra | O que garante | Cardinalidade no modelo | Erro |
|---|---|---|---|
| R1 | todo jogo tem exatamente 2 jogadores | Jogo `(2,2)` em Joga | `R1: …` |
| R3 | todo participante (jogador ou árbitro) está em pelo menos 1 jogo | Participante `(1,n)` em Joga / Arbitra | `R3: …` |
| R5 | todo jogo tem pelo menos 1 movimento | Jogo `(1,n)` em Movimento | `R5: …` |
| Salão | todo salão sedia pelo menos 1 jogo | Salão `(1,n)` em Celebra | `Salao: …` |

## Por que `CHECK` e `FOREIGN KEY` não resolvem

- **`CHECK` só enxerga a própria linha.** O PostgreSQL não aceita subconsulta em `CHECK`. Contar linhas em `Joga` ou checar se um `Salao` aparece em `Jogo` exige olhar outra tabela.
- **`FOREIGN KEY` só cobra um lado.** `fk_joga_jogo` garante que todo `Joga` aponta para um `Jogo` válido, mas não obriga o `Jogo` a ter filhos em `Joga` ou `Movimento`, nem obriga `Participante` e `Salao` a terem jogos.
- **`UNIQUE` limita o máximo, não o mínimo.** `uq_joga_cor (num_consecutivo, cor)` com `ck_joga_cor` impede repetir cor, mas não impede um jogo ficar com 1 ou 0 jogadores.
- **Ordem de inserção na transação.** A FK exige que `Jogo` exista antes de `Joga` e `Movimento` (e que `Participante` e `Salao` existam antes do `Jogo`). Toda inserção passa por um instante sem filhos.

Por isso, as quatro regras são triggers que contam linhas na tabela relacionada.

## Triggers adiados e o trigger imediato da R1

**Triggers adiados.** As quatro regras usam `CREATE CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED ... FOR EACH ROW`. O trigger é enfileirado no comando, mas só roda no `COMMIT`, com a transação inteira já visível. Assim, o cadastro normal funciona:

```sql
BEGIN;
INSERT INTO Jogo ...;       -- 0 jogadores e 0 movimentos: ainda não é erro
INSERT INTO Joga ...;       -- Brancas
INSERT INTO Joga ...;       -- Pretas
INSERT INTO Movimento ...;
COMMIT;                     -- R1, R3, R5 e Salão são conferidas aqui