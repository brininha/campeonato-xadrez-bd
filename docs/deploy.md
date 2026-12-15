# Publicar a app

O banco fica no Neon e a app no Render, os dois em planos gratuitos. O professor abre a URL no navegador, sem instalar nada.

Combinados:

- O banco da nuvem só é recriado a partir da `main`, depois do merge. Para desenvolver, use o banco local (Docker).
- A `DATABASE_URL` e o `ADMIN_TOKEN` ficam só no painel do Render e num lugar combinado do grupo. **Nunca no repositório.**

## 1. Banco no Neon

1. Crie uma conta em <https://neon.tech> e um projeto com **PostgreSQL 16**, na região mais próxima (São Paulo, se houver). Confira os limites do plano gratuito na hora de criar.
2. No painel do projeto, em *Connect*, copie a *connection string*. Na janela, escolha o formato **Connection string**, e não o trecho do *psql*. Ela tem o formato `postgresql://usuario:senha@host/neondb?sslmode=require`, sem aspas e sem nada antes de `postgresql://`. Essa é a `DATABASE_URL`.
3. **O banco do Neon nasce vazio.** Carregue o esquema e o seed de um destes jeitos. Enquanto isso não for feito, a app abre, mas mostra "O banco ainda está vazio".
   - **Pela app**, depois do passo 2: abra *Laboratório → Recarregar o seed* e digite o `ADMIN_TOKEN`. Esse é o jeito mais fácil.
   - **Pelo terminal**, sem instalar o psql, usando a imagem do PostgreSQL. Rode da raiz do repositório, na `main` atualizada:

     ```bash
     docker run --rm -v "$PWD/db:/db:ro" postgres:16 psql "COLE_A_DATABASE_URL_AQUI" -f /db/reset.sql
     ```

4. Confira com o DBeaver, usando a mesma `DATABASE_URL`, que as tabelas e as 5 funções existem.

Dica: o Neon tem *branches* de banco. Dá para criar uma cópia e testar nela antes de mexer no banco principal.

## 2. App no Render

1. Crie uma conta em <https://render.com> e entre com o GitHub.
2. Clique em *New → Blueprint* e escolha o repositório `campeonato-xadrez-bd`. O Render lê o `render.yaml` da raiz:
   - constrói a imagem de `web/Dockerfile`;
   - usa o plano gratuito;
   - faz deploy automático a cada merge na `main`;
   - usa `/saude` para saber se a app está no ar.
3. Quando o Render pedir a `DATABASE_URL`, cole a do Neon. O `ADMIN_TOKEN` é gerado sozinho: veja e copie em *Environment* para usar no botão de recarga.
4. Espere o primeiro deploy e abra a URL que o Render mostrar. A nossa é <https://commit-mate.onrender.com>.

## 3. Conferir

- Abra `/saude`. Deve responder `{"app": "ok", "banco": "ok"}`.
- Rode as 5 consultas e o *Rodar todos* do laboratório.
- Abra a URL de outra rede (o celular sem Wi-Fi) e numa aba anônima.
- Coloque a URL no README, no relatório e no Notion.

## Cuidados

- **Erro `missing "=" after "psql"` no log do Render.** A `DATABASE_URL` foi colada com o comando do psql na frente. Edite em *Environment* para deixar só a string que começa com `postgresql://`.

- **Primeira abertura lenta.** No plano gratuito, o Render desliga a app depois de um tempo sem acesso e o Neon suspende o banco. O primeiro acesso depois disso pode levar perto de um minuto. Abra a URL um pouco antes de mostrar a app.
- **Dados bagunçados.** O laboratório nunca grava nada, porque toda tentativa termina em `ROLLBACK`. Os cadastros gravam de verdade. Se alguém bagunçar os dados, use *Recarregar o seed*.
- **Trocar a senha de recarga.** Mude o `ADMIN_TOKEN` em *Environment*, no Render, e a app reinicia com a senha nova.
