-- ============================================================================
-- 04_seed.sql: dados de teste
-- Responsável: Frente 1.
--
-- Poucos dados, escolhidos para que cada consulta tenha casos que entram e
-- casos que ficam de fora, e para que todas as restrições sejam respeitadas.
--
-- POR QUE UMA TRANSAÇÃO SÓ: as regras de "pelo menos" (R3: todo participante
-- em um jogo; todo salão com um jogo; R5: todo jogo com movimento) e a R1
-- (exatamente dois jogadores) são triggers adiados, verificados no COMMIT.
-- Se os participantes entrassem numa transação e os jogos em outra, o
-- primeiro COMMIT já falharia com R3. Com tudo num BEGIN ... COMMIT, as
-- regras são verificadas uma vez, no fim, com todos os dados presentes.
--
-- Ordem dos INSERT: quem é referenciado vem antes (Pais antes de
-- Participante, Salao antes de Jogo, Jogo antes de Joga e Movimento). Os
-- triggers imediatos (R2, R4, R7, tipos) já encontram tudo o que precisam.
--
-- ----------------------------------------------------------------------------
-- RESULTADOS ESPERADOS (escritos antes de rodar; base dos testes)
-- ----------------------------------------------------------------------------
-- Consulta 1, hotel com mais jogos (Z = intervalo de datas):
--   sem filtro            -> Hotel Xadrez Real, 4 jogos
--   15/11/2024 a 15/11    -> Hotel Xadrez Real, 2 jogos
--   16/11/2024 a 17/11    -> EMPATE: Hotel Bispo Branco e Hotel Xadrez Real, 2 jogos cada
--
-- Consulta 2, árbitros de jogos com jogadores do país X (nome e país, sem repetir):
--   X = Brasil            -> Anika Sharma (Índia), Helena Duarte (Estados Unidos)
--                            (Helena arbitrou dois jogos com brasileiros e aparece uma vez;
--                             Olga e Rafael só arbitraram jogos sem brasileiros)
--   X = Noruega           -> Anika Sharma, Helena Duarte, Rafael Lima
--
-- Consulta 3, jogadores que só jogaram em hotéis onde estavam hospedados no dia:
--   -> Magnus Carlsen      (dois hotéis, hospedado em cada um no dia do jogo)
--      Ian Nepomniachtchi  (idem)
--      Fabiano Caruana     (idem)
--      Praggnanandhaa Rameshbabu
--      Rafael Leitão       (hospedagem de um dia só, igual ao dia do jogo: datas inclusivas)
--   ficam de fora:
--      Krikor Mekhitarian  (jogou no Grand Plaza sem estar hospedado lá)
--      Gukesh Dommaraju    (jogou no Bispo Branco sem estar hospedado lá)
--      Aryan Tari          (hospedado só em outro hotel)
--      Hikaru Nakamura     (hospedado no Bispo Branco, mas saiu na véspera do jogo)
--      Daniil Dubov        (hospedado no Xadrez Real, mas saiu na véspera do jogo)
--   árbitros nunca aparecem (a consulta é só de jogadores).
--
-- Consulta 4, participantes que foram jogador e árbitro (histórico + papel atual):
--   -> Olga Volkova  (jogadora em 2021, árbitra hoje)
--      Aryan Tari    (árbitro em 2024, jogador hoje)
--      Rafael Lima   (jogador em 2021 e árbitro em 2023, ambos no histórico)
--   ficam de fora: Helena Duarte (só árbitra), Carlsen, Nepomniachtchi e
--   Mekhitarian (só jogadores).
--
-- Consulta 5, programação (Y = hotel, Z = datas), ordem: hotel, data, salão:
--   sem filtro -> jogos 3, 7 | 6, 8 | 2, 1, 5, 4
--     Grand Plaza Hotel:  15/11 Salão Atlântico (3); 16/11 Salão Copacabana (7)
--     Hotel Bispo Branco: 16/11 Salão Torre (6);     17/11 Salão Torre (8)
--     Hotel Xadrez Real:  15/11 Salão Dama (2), Salão Rei (1);
--                         16/11 Salão Dama (5), Salão Rei (4)
--   Note que o jogo 2 vem antes do 1: a ordem é pelo NOME do salão (Dama < Rei),
--   não pelo código nem pela ordem de inserção.
--   Y = Hotel Xadrez Real (1)            -> 2, 1, 5, 4
--   Y = Hotel Xadrez Real, Z = 16/11     -> 5, 4
--
-- Restrições (o seed respeita todas):
--   R1  todo jogo tem um jogador de Brancas e um de Pretas
--   R2  nenhum árbitro tem jogador do próprio país no jogo
--   R3  todo jogador joga e todo árbitro arbitra ao menos um jogo
--   R4  entradas <= capacidade (jogo 4 tem exatamente a capacidade: 500/500)
--   R5  todo jogo tem movimentos
--   R7  as jornadas 2 e 3 caem no mesmo dia (16/11) e usam salões diferentes
--   Extra: os 5 salões têm jogo; árbitros só arbitram e jogadores só jogam
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- Países: numeração pela ordem alfabética
-- ----------------------------------------------------------------------------
INSERT INTO Pais (num_pais, nome, qtd_clubes_xadrez) VALUES
(1, 'Brasil',         120),
(2, 'Estados Unidos', 280),
(3, 'Índia',          310),
(4, 'Noruega',         45),
(5, 'Rússia',         350);

-- ----------------------------------------------------------------------------
-- Hotéis e salões
-- Os hotéis 1 e 2 têm salões com os mesmos códigos (1 e 2): o salão só é
-- identificado junto com o hotel (entidade fraca).
-- No Xadrez Real, o código 1 é o "Rei" e o 2 é a "Dama": em ordem de nome,
-- a Dama vem primeiro, o que a consulta 5 precisa mostrar.
-- ----------------------------------------------------------------------------
INSERT INTO Hotel (cod_hotel, nome, telefone_contato, num, estado, cep, cidade, logradouro, bairro) VALUES
(1, 'Hotel Xadrez Real',  '11999998888', '100',  'SP', '01001000', 'São Paulo',      'Rua das Torres',    'Centro'),
(2, 'Grand Plaza Hotel',  '21988887777', '250',  'RJ', '22021001', 'Rio de Janeiro', 'Av. Atlântica',     'Copacabana'),
(3, 'Hotel Bispo Branco', '31977776666', '1500', 'MG', '30130001', 'Belo Horizonte', 'Av. Afonso Pena',   'Centro');

INSERT INTO Salao (cod_salao, cod_hotel, nome, capacidade) VALUES
(1, 1, 'Salão Rei',        500),
(2, 1, 'Salão Dama',       200),
(1, 2, 'Salão Atlântico',  350),
(2, 2, 'Salão Copacabana', 150),
(1, 3, 'Salão Torre',      120);

INSERT INTO MeioTransmissao (cod_meio, tipo_meio_transmissao) VALUES
(1, 'Internet - Twitch'),
(2, 'Internet - YouTube'),
(3, 'Televisão fechada'),
(4, 'Rádio');

INSERT INTO TransmissaoSalao (cod_meio, cod_salao, cod_hotel) VALUES
(1, 1, 1),
(2, 1, 1),
(3, 1, 1),
(2, 2, 1),
(3, 1, 2),
(1, 2, 2),
(4, 1, 3);

-- ----------------------------------------------------------------------------
-- Campeonatos anteriores (histórico)
-- ----------------------------------------------------------------------------
INSERT INTO CampeonatoParticipado (cod_campeonato, nome) VALUES
(1, 'Mundial de Xadrez 2021'),
(2, 'Copa do Mundo de Xadrez 2023'),
(3, 'Aberto da Noruega 2024');

-- ----------------------------------------------------------------------------
-- Participantes: 10 jogadores (nível 1 a 10) e 4 árbitros (nível NULL)
-- Os nomes dos árbitros são fictícios.
-- ----------------------------------------------------------------------------
INSERT INTO Participante (num_associado, primeiro_nome, nome_meio, sobrenome, num_pais,
                          nivel_jogo, tipo_participante, telefone_contato, num, estado, cep,
                          cidade, logradouro, bairro) VALUES
(101, 'Magnus',         NULL, 'Carlsen',        4, 10,   'Jogador', '4799999999',  '10', NULL, NULL,       'Oslo',           'Karl Johans gate',  'Sentrum'),
(102, 'Krikor',         NULL, 'Mekhitarian',    1,  8,   'Jogador', '11977776666', '55', 'SP', '01305000', 'São Paulo',      'Rua Augusta',       'Consolação'),
(103, 'Ian',            NULL, 'Nepomniachtchi', 5,  9,   'Jogador', '7499999999',  '12', NULL, NULL,       'Moscou',         'Rua Tverskaya',     'Centro'),
(104, 'Hikaru',         NULL, 'Nakamura',       2,  9,   'Jogador', '1555500001',  '20', 'FL', NULL,       'Miami',          'Ocean Drive',       'South Beach'),
(105, 'Fabiano',        NULL, 'Caruana',        2,  9,   'Jogador', '1555500002',  '31', 'MO', NULL,       'Saint Louis',    'Euclid Avenue',     'Central West End'),
(106, 'Gukesh',         NULL, 'Dommaraju',      3,  9,   'Jogador', '9144400001',  '7',  NULL, NULL,       'Chennai',        'Anna Salai',        'Teynampet'),
(107, 'Praggnanandhaa', NULL, 'Rameshbabu',     3,  8,   'Jogador', '9144400002',  '15', NULL, NULL,       'Chennai',        'Mount Road',        'Padi'),
(108, 'Rafael',         NULL, 'Leitão',         1,  8,   'Jogador', '98988887777', '300','MA', '65010000', 'São Luís',       'Rua Grande',        'Centro'),
(109, 'Aryan',          NULL, 'Tari',           4,  7,   'Jogador', '4799990002',  '3',  NULL, NULL,       'Stavanger',      'Kirkegata',         'Sentrum'),
(110, 'Daniil',         NULL, 'Dubov',          5,  8,   'Jogador', '7499990002',  '44', NULL, NULL,       'Moscou',         'Rua Arbat',         'Arbat'),
(201, 'Helena',         NULL, 'Duarte',         2, NULL, 'Arbitro', '1555500003',  '40', 'NY', NULL,       'Nova York',      'Broadway',          'Midtown'),
(202, 'Rafael',         NULL, 'Lima',           1, NULL, 'Arbitro', '11955554444', '77', 'SP', '01310100', 'São Paulo',      'Av. Paulista',      'Bela Vista'),
(203, 'Olga',           NULL, 'Volkova',        5, NULL, 'Arbitro', '7477777777',  '8',  NULL, NULL,       'São Petersburgo','Nevsky Prospekt',   'Centro'),
(204, 'Anika',          NULL, 'Sharma',         3, NULL, 'Arbitro', '9144400003',  '21', NULL, NULL,       'Mumbai',         'Marine Drive',      'Churchgate');

-- ----------------------------------------------------------------------------
-- Histórico de participação (consulta 4)
--   Olga (203): jogadora em 2021 e árbitra hoje            -> aparece
--   Tari (109): árbitro em 2024 e jogador hoje              -> aparece
--   Rafael Lima (202): jogador em 2021, árbitro em 2023     -> aparece
--   Helena (201): só árbitra                                -> não aparece
--   Carlsen, Nepomniachtchi, Mekhitarian: só jogadores      -> não aparecem
-- ----------------------------------------------------------------------------
INSERT INTO Participacao (num_associado, cod_campeonato, papel_desempenhado) VALUES
(101, 1, 'Jogador'),
(101, 2, 'Jogador'),
(103, 1, 'Jogador'),
(102, 2, 'Jogador'),
(203, 1, 'Jogador'),
(202, 1, 'Jogador'),
(202, 2, 'Arbitro'),
(201, 2, 'Arbitro'),
(109, 3, 'Arbitro');

-- ----------------------------------------------------------------------------
-- Hospedagens (consulta 3). Datas inclusivas.
-- Cada linha diz o que ela testa em relação aos jogos do jogador.
-- ----------------------------------------------------------------------------
INSERT INTO Hospedagem (num_associado, cod_hotel, dt_inicio, dt_fim) VALUES
(101, 1, '2024-11-14', '2024-11-15'),  -- Carlsen: jogo 1 (Xadrez Real, 15/11)
(101, 3, '2024-11-16', '2024-11-17'),  --          jogo 6 (Bispo Branco, 16/11)  -> aparece
(102, 1, '2024-11-14', '2024-11-18'),  -- Mekhitarian: jogo 2 ok; jogo 7 no Grand Plaza sem hospedagem -> fora
(103, 1, '2024-11-14', '2024-11-15'),  -- Nepomniachtchi: jogo 1 (Xadrez Real, 15/11)
(103, 2, '2024-11-16', '2024-11-17'),  --                 jogo 7 (Grand Plaza, 16/11) -> aparece
(104, 1, '2024-11-14', '2024-11-16'),  -- Nakamura: jogo 2 ok
(104, 3, '2024-11-15', '2024-11-16'),  --           jogo 8 no Bispo Branco em 17/11: já tinha saído -> fora
(105, 2, '2024-11-14', '2024-11-15'),  -- Caruana: jogo 3 (Grand Plaza, 15/11)
(105, 3, '2024-11-16', '2024-11-18'),  --          jogo 6 (Bispo Branco, 16/11) -> aparece
(106, 2, '2024-11-13', '2024-11-18'),  -- Gukesh: jogo 3 ok; jogo 8 no Bispo Branco sem hospedagem -> fora
(107, 1, '2024-11-15', '2024-11-17'),  -- Praggnanandhaa: jogo 5 (Xadrez Real, 16/11) -> aparece
(108, 1, '2024-11-16', '2024-11-16'),  -- Leitão: um dia só, o do jogo 4 -> aparece (datas inclusivas)
(109, 2, '2024-11-15', '2024-11-17'),  -- Tari: hospedado no Grand Plaza, jogou no Xadrez Real -> fora
(110, 1, '2024-11-10', '2024-11-15'),  -- Dubov: Xadrez Real até 15/11, jogo 4 em 16/11 -> fora
(201, 1, '2024-11-14', '2024-11-17'),  -- árbitros também se hospedam, mas não entram na consulta 3
(201, 2, '2024-11-16', '2024-11-17'),
(202, 1, '2024-11-15', '2024-11-17'),
(203, 2, '2024-11-14', '2024-11-15'),
(203, 3, '2024-11-17', '2024-11-18'),
(204, 1, '2024-11-14', '2024-11-15'),
(204, 3, '2024-11-16', '2024-11-16');

-- ----------------------------------------------------------------------------
-- Jornadas: a 2 e a 3 caem no mesmo dia (R7 tem que olhar a data, não o código)
-- ----------------------------------------------------------------------------
INSERT INTO Jornada (cod_jornada, dia, mes, ano) VALUES
(1, 15, 11, 2024),
(2, 16, 11, 2024),
(3, 16, 11, 2024),
(4, 17, 11, 2024);

-- ----------------------------------------------------------------------------
-- Jogos: (num, entradas, salão, hotel, jornada, árbitro)
--
--  Jogo | Data  | Hotel / salão               | Brancas x Pretas                    | Árbitro
--  1    | 15/11 | Xadrez Real / Rei           | Carlsen (NOR) x Nepomniachtchi (RUS) | Helena (EUA)
--  2    | 15/11 | Xadrez Real / Dama          | Mekhitarian (BRA) x Nakamura (EUA)   | Anika (IND)
--  3    | 15/11 | Grand Plaza / Atlântico     | Gukesh (IND) x Caruana (EUA)         | Olga (RUS)
--  4    | 16/11 | Xadrez Real / Rei           | Leitão (BRA) x Dubov (RUS)           | Helena (EUA)
--  5    | 16/11 | Xadrez Real / Dama          | Tari (NOR) x Praggnanandhaa (IND)    | Rafael (BRA)
--  6    | 16/11 | Bispo Branco / Torre        | Caruana (EUA) x Carlsen (NOR)        | Anika (IND)
--  7    | 16/11 | Grand Plaza / Copacabana    | Nepomniachtchi (RUS) x Mekhitarian (BRA) | Helena (EUA)
--  8    | 17/11 | Bispo Branco / Torre        | Nakamura (EUA) x Gukesh (IND)        | Olga (RUS)
--
-- Jogos por hotel: Xadrez Real 4, Grand Plaza 2, Bispo Branco 2.
-- ----------------------------------------------------------------------------
INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao, cod_hotel, cod_jornada, num_arbitro) VALUES
(1, 450, 1, 1, 1, 201),
(2, 180, 2, 1, 1, 204),
(3, 300, 1, 2, 1, 203),
(4, 500, 1, 1, 2, 201),  -- lotado: entradas = capacidade (R4 permite)
(5, 150, 2, 1, 3, 202),  -- jornada 3, mesmo dia da 2, mas em outro salão (R7 permite)
(6, 100, 1, 3, 2, 204),
(7, 140, 2, 2, 3, 201),
(8,  90, 1, 3, 4, 203);  -- Salão Torre de novo, mas em outro dia (R7 permite)

INSERT INTO Joga (num_consecutivo, num_associado, cor) VALUES
(1, 101, 'Brancas'), (1, 103, 'Pretas'),
(2, 102, 'Brancas'), (2, 104, 'Pretas'),
(3, 106, 'Brancas'), (3, 105, 'Pretas'),
(4, 108, 'Brancas'), (4, 110, 'Pretas'),
(5, 109, 'Brancas'), (5, 107, 'Pretas'),
(6, 105, 'Brancas'), (6, 101, 'Pretas'),
(7, 103, 'Brancas'), (7, 102, 'Pretas'),
(8, 104, 'Brancas'), (8, 106, 'Pretas');

-- ----------------------------------------------------------------------------
-- Movimentos: todo jogo tem pelo menos um (R5)
-- ----------------------------------------------------------------------------
INSERT INTO Movimento (num_consecutivo, num_ordem, jogada, comentario) VALUES
(1, 1, 'e4',   'Abertura clássica das Brancas'),
(1, 2, 'e5',   'Resposta simétrica das Pretas'),
(1, 3, 'Nf3',  'Desenvolvimento do cavalo'),
(2, 1, 'd4',   'Peão da dama'),
(2, 2, 'Nf6',  'Defesa índia'),
(3, 1, 'c4',   'Abertura inglesa'),
(3, 2, 'e5',   'Resposta central'),
(3, 3, 'Nc3',  NULL),
(4, 1, 'e4',   NULL),
(4, 2, 'c5',   'Defesa siciliana'),
(5, 1, 'Nf3',  'Abertura Réti'),
(6, 1, 'd4',   NULL),
(6, 2, 'd5',   'Gambito da dama recusado à vista'),
(6, 3, 'c4',   'Gambito da dama'),
(7, 1, 'e4',   NULL),
(7, 2, 'e6',   'Defesa francesa'),
(8, 1, 'g3',   'Abertura com fianqueto'),
(8, 2, 'Nf6',  NULL);

COMMIT;
