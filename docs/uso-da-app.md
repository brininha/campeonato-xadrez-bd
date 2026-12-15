# Como usar a aplicação web

Guia rápido da app do Commit Mate: o que tem em cada aba e como usar. Há também um [vídeo de 3 minutos](video/commit-mate-tour.mp4) com o mesmo tour, com legendas e setas. Os prints foram tirados da app rodando localmente com o seed do `04_seed.sql`.

**Princípio da app:** ela não confere nenhuma regra. Ela só manda o SQL, e quem aceita ou recusa é o banco, por meio das constraints e dos triggers. Quando o banco recusa, a página mostra a mensagem dele e o SQL exato que foi enviado.

## Como abrir

- **Localmente:** `docker-compose up --build` e abra <http://localhost:8000>. Detalhes no [README](../README.md).
- **Publicada:** <https://commit-mate.onrender.com>. Se a app ficou um tempo sem acesso, a primeira abertura pode levar perto de um minuto ([por quê](deploy.md)).

O menu no topo tem cinco abas: **Jogos**, **Novo jogo**, **Cadastros**, **Consultas** e **Laboratório**.

## Jogos (página inicial)

A programação do campeonato: todos os jogos, por data, hotel e salão, com os jogadores, o árbitro e o país de cada um. A coluna *Entradas* mostra as entradas vendidas e a capacidade do salão (`300 / 350`).

O seletor *Hotel* filtra a lista. O botão *Novo jogo* leva ao assistente.

![Página inicial com a programação dos jogos](img/app/01-jogos.png)

## Novo jogo

Um jogo só existe junto com os dois jogadores e pelo menos um movimento (R1 e R5). Por isso, o jogo não é cadastrado tabela por tabela: este assistente grava tudo numa transação só (`BEGIN ... COMMIT`). Se alguma regra falhar, nada é gravado.

1. O *Número do jogo* já vem com o próximo número livre.
2. Escolha o salão, a jornada (o dia), o árbitro e quem joga de brancas e de pretas. Informe as entradas vendidas.
3. Em *Movimentos*, escreva uma jogada por linha. Um comentário é opcional e vai depois de `#`, por exemplo `e4 # abertura do rei`.
4. Clique em *Gravar jogo*.

![Formulário do novo jogo preenchido](img/app/02-novo-jogo.png)

**Quando o banco recusa**, a página mostra o motivo, com a regra em destaque, e o SQL enviado. Os dados que você preencheu continuam no formulário para corrigir. No exemplo, o jogo foi enviado sem movimentos e a R5 recusou no `COMMIT`:

![Novo jogo recusado pela R5](img/app/03-novo-jogo-erro.png)

**Quando dá certo**, a app volta para a página inicial com uma confirmação, e o jogo já aparece na lista:

![Jogo gravado com sucesso](img/app/04-novo-jogo-ok.png)

## Cadastros

As 13 tabelas do banco, cada uma num cartão com a descrição e o número de registros. Clique no nome para abrir a tabela.

![Página de cadastros com as 13 tabelas](img/app/05-cadastros.png)

Cada tabela abre numa lista com os botões:

- **Incluir:** cadastra um registro novo.
- **Editar:** altera um registro.
- **Apagar:** pede confirmação antes. Algumas chaves estrangeiras têm `ON DELETE CASCADE`, então apagar um registro pode apagar junto os que dependem dele.

![Lista de participantes](img/app/06-cadastro-lista.png)

Nos formulários, as chaves estrangeiras aparecem como listas de opções com nomes, não como números soltos. Por exemplo, o salão aparece como "Hotel · Salão".

![Formulário de edição de um jogo](img/app/07-cadastro-editar.png)

Toda gravação passa pelas regras do banco, igual ao Novo jogo. No exemplo, o jogo 1 foi editado para 9999 entradas num salão de 500 lugares, e a R4 recusou:

![Edição recusada pela R4](img/app/08-cadastro-erro.png)

Duas tabelas têm um caminho próprio:

- **Jogos:** no lugar de *Incluir*, o botão é *Novo jogo (assistente)* e leva à aba *Novo jogo*. Aqui se edita ou apaga.
- **Participantes:** pela R3, um participante novo só é aceito junto com um jogo dele. Cadastrar só o participante é recusado de propósito.

## Consultas

As 5 consultas do enunciado, uma por cartão. Cada uma chama a função do banco (`consulta_1` a `consulta_5`, do `03_consultas.sql`).

- Os filtros X (país), Y (hotel) e Z (período ou dia) aparecem conforme a consulta. Um campo vazio significa "sem filtro". Na consulta 2 o país é obrigatório e vem com Brasil.
- Clique em *Rodar*. O resultado aparece embaixo, sem recarregar a página, com o número de linhas e o `SELECT` exato que foi executado.

![Consulta 1: hotel com mais jogos](img/app/09-consulta-1.png)

![Consulta 2: árbitros de jogos com jogadores do Brasil](img/app/10-consulta-2.png)

## Laboratório

Esta é a página que mostra as restrições funcionando. Cada caso tenta violar uma regra e mostra se o banco recusou.

- Todos os casos partem do mesmo **jogo novo válido**, e cada um muda uma coisa só. O primeiro caso, *Controle*, é esse jogo sem nenhuma mudança e tem que ser aceito. Ele prova que as recusas dos outros casos vêm da regra testada, e não de um caso mal montado.
- O número do jogo e o dia são escolhidos livres na hora: o jogo é o 99, ou o seguinte ao maior que existir, numa jornada nova criada num dia sem jogos. Por isso, jogos cadastrados pela app não atrapalham os casos.
- *Tentar* roda um caso; *Rodar todos* roda os 14.
- **Nada é gravado.** Toda tentativa termina em `ROLLBACK`, antes com `SET CONSTRAINTS ALL IMMEDIATE`, para os triggers adiados também rodarem.

![Laboratório depois de rodar todos os casos](img/app/11-laboratorio.png)

Cada caso mostra a regra testada, quem a implementou, o SQL da tentativa (em *SQL da tentativa*), o veredito e a mensagem do banco:

![Caso da R4 recusado pela regra](img/app/12-lab-caso.png)

O veredito pode ser:

| Veredito | Significado |
|---|---|
| **Recusado pela regra, como esperado** | O banco recusou com a regra testada (`R4: ...`) ou com a constraint esperada. É o resultado certo. |
| **Aceito, como esperado** | Só no *Controle*: o jogo válido foi aceito e desfeito com `ROLLBACK`. |
| **Recusado, mas devia ser aceito** | Só no *Controle*: o jogo válido foi recusado. Algo nos dados ou nos triggers está errado (veja o *Cuidado* abaixo). |
| **Recusado, mas por outro motivo** | O banco recusou, mas não pela regra testada. Leia a mensagem. |
| **Aceito: esta restrição ainda não está no banco** | Nada recusou a violação, então a regra está faltando. Mesmo assim nada foi gravado (`ROLLBACK`). |

**Cuidado:** os casos usam alguns registros do seed: o Salão Atlântico do Grand Plaza Hotel, o árbitro Rafael Lima e os jogadores Magnus Carlsen e Gukesh Dommaraju. Se alguém apagar ou alterar esses registros pela app, os casos passam a ser recusados por outro motivo. Nesse caso, recarregue o seed (abaixo).

### Recarregar os dados

No fim do Laboratório. Apaga tudo e roda de novo os arquivos `01` a `05` de `db/`, como o `reset.sql`. Use quando os dados ficarem bagunçados pelos cadastros.

Pede a senha de administração, que é a variável `ADMIN_TOKEN` do servidor:

- **Na app publicada:** está no painel do Render, em *Environment*.
- **No Docker local:** suba com `ADMIN_TOKEN=uma-senha docker-compose up`. Sem a variável, o botão fica desligado.

![Formulário de recarga do seed](img/app/13-recarregar.png)

![Banco recriado](img/app/14-recarregado.png)

## Como ler uma recusa do banco

Toda recusa aparece num quadro com a borda vermelha:

- **No título:** o tipo do erro, como "Regra do campeonato (trigger)", "Valor repetido" ou "Chave estrangeira". Se a recusa veio de um trigger, o prefixo da mensagem aparece destacado: `R1` a `R7`, `Salao` (salão sem jogo) ou `Tipo` (jogador × árbitro).
- **No corpo:** a mensagem do PostgreSQL. Ela é escrita pelos triggers (`R4: o jogo 1 tem 9999 entradas...`) ou pelo próprio banco, e aí cita a constraint.
- **Em *SQL enviado ao banco*:** os comandos exatos, do `BEGIN` ao `COMMIT` ou `ROLLBACK`. Termina em `COMMIT` quando a recusa veio de um trigger adiado, checado na confirmação. Termina em `ROLLBACK` quando a recusa foi imediata, no próprio comando.
