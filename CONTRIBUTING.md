# Como contribuir

## Fluxo

1. Pegue uma tarefa no kanban do Notion e mude para "Em andamento".
2. Crie uma branch a partir da `main` atualizada, com o prefixo da sua frente:

   ```bash
   git switch main && git pull
   git switch -c f3/r1-dois-jogadores
   ```

   | Prefixo | Frente |
   |---|---|
   | `f1/` | Esquema, dados e menu |
   | `f2/` | Consultas |
   | `f3/` | Restrições de cardinalidade |
   | `f4/` | Restrições de regras e testes |
   | `f5/` | Aplicação web |
   | `docs/` | Relatório, diagramas, vídeo |

3. Faça commits pequenos, com mensagem no imperativo dizendo o que muda: `Adiciona trigger da R1`, `Corrige ordenação da consulta 5`.
4. Antes de abrir o PR, rode do zero:

   ```bash
   psql -d xadrez -f db/reset.sql
   pytest
   ```

5. Abra o pull request para a `main`, preencha o modelo e peça revisão a alguém de **outra** frente.
6. Merge só com uma aprovação e os testes passando. Depois, apague a branch.

## Revisão cruzada

- A Frente 3 revisa a 4 e vice-versa.
- A Frente 2 confere se o seed cobre as consultas.
- A Frente 1 revisa as consultas.

## Regras do código

- Todo trigger levanta `RAISE EXCEPTION 'R<n>: <mensagem em português>'`.
- Jogo novo sempre numa transação só: Jogo + 2 Joga + pelo menos 1 Movimento.
- Escreva o resultado esperado de cada consulta **antes** de rodar.
- O esquema (`db/01_schema.sql`) congela na segunda, 07/12. Mudança depois disso só avisando o grupo.
- Nunca coloque senhas nem a `DATABASE_URL` real no repositório: use um `.env` local (veja `.env.example`).
