-- ============================================================================
-- 04_seed.sql: dados de teste
-- Responsável: Frente 1.
--
-- VERSÃO INICIAL: são os dados de teste corrigidos da Parte 2
-- (parte2_dados_teste.sql). A Frente 1 acrescenta os casos que cada consulta
-- precisa (ver "Plano de testes" no Notion). Com os triggers adiados das
-- Frentes 3 e 4, cada jogo novo entra numa transação:
-- Jogo + 2 Joga + pelo menos 1 Movimento.
-- ============================================================================

BEGIN;

-- ============================================================================
-- Dados de teste - versao corrigida (Parte 2)
-- Respeita as regras do enunciado: cada jogo tem 2 jogadores de paises
-- diferentes do arbitro, cada jogo tem movimentos, cada participante joga
-- ao menos um jogo e num_pais segue a ordem alfabetica.
-- Nomes de arbitros sao ficticios.
-- ============================================================================

-- Paises (numeracao alfabetica: Brasil, Estados Unidos, Noruega, Russia)
INSERT INTO Pais (num_pais, nome, qtd_clubes_xadrez) VALUES
(1, 'Brasil', 120),
(2, 'Estados Unidos', 280),
(3, 'Noruega', 45),
(4, 'Russia', 350);

INSERT INTO Hotel (cod_hotel, nome, telefone_contato, num, estado, cep, cidade, logradouro, bairro) VALUES
(1, 'Hotel Xadrez Real', '11999998888', '100', 'SP', '01001000', 'Sao Paulo', 'Rua das Torres', 'Centro'),
(2, 'Grand Plaza Hotel', '21988887777', '250', 'RJ', '20001000', 'Rio de Janeiro', 'Av Atlantica', 'Copacabana');

INSERT INTO MeioTransmissao (cod_meio, tipo_meio_transmissao) VALUES
(1, 'Internet - Twitch'),
(2, 'Internet - YouTube'),
(3, 'Televisao Fechada');

INSERT INTO Salao (cod_salao, cod_hotel, capacidade) VALUES
(1, 1, 500),
(2, 1, 200),
(1, 2, 350);

INSERT INTO TransmissaoSalao (cod_meio, cod_salao, cod_hotel) VALUES
(1, 1, 1),
(2, 1, 1),
(3, 1, 2);

INSERT INTO CampeonatoParticipado (cod_campeonato, nome) VALUES
(1, 'Mundial de Xadrez 2021'),
(2, 'Copa do Mundo de Xadrez 2023');

-- Jogadores (nivel 1 a 10) e arbitros (nivel NULL)
INSERT INTO Participante (num_associado, primeiro_nome, nome_meio, sobrenome, num_pais,
                          nivel_jogo, tipo_participante, telefone_contato, num, estado, cep,
                          cidade, logradouro, bairro) VALUES
(101, 'Magnus',  NULL, 'Carlsen',        3, 10,   'Jogador', '0047999999',    '10', 'OS', '00000000', 'Oslo',          'Rua Fria',       'Centro'),
(102, 'Krikor',  NULL, 'Mekhitarian',    1, 8,    'Jogador', '11977776666',   '55', 'SP', '02002000', 'Sao Paulo',     'Rua Augusta',    'Consolacao'),
(103, 'Ian',     NULL, 'Nepomniachtchi', 4, 9,    'Jogador', '0074999999',    '12', 'MO', '00000000', 'Moscou',        'Praca Vermelha', 'Centro'),
(201, 'Helena',  NULL, 'Duarte',         2, NULL, 'Arbitro', '0015555555',    '40', 'NY', '10001000', 'Nova York',     'Broadway',       'Midtown'),
(202, 'Rafael',  NULL, 'Lima',           1, NULL, 'Arbitro', '11955554444',   '77', 'SP', '01310100', 'Sao Paulo',     'Av Paulista',    'Bela Vista'),
(203, 'Olga',    NULL, 'Volkova',        4, NULL, 'Arbitro', '0074777777',    '8',  'MO', '00000000', 'Moscou',        'Rua Arbat',      'Centro');

-- Participacao em campeonatos anteriores (papel = Jogador ou Arbitro).
-- 203 foi jogador antes de ser arbitro (enunciado: "um arbitro pode ter sido jogador antes").
INSERT INTO Participacao (num_associado, cod_campeonato, papel_desempenhado) VALUES
(101, 1, 'Jogador'),
(103, 1, 'Jogador'),
(102, 2, 'Jogador'),
(203, 1, 'Jogador'),
(203, 2, 'Arbitro'),
(201, 2, 'Arbitro');

-- Hospedagens (todo participante tem ao menos uma)
INSERT INTO Hospedagem (num_associado, cod_hotel, dt_inicio, dt_fim) VALUES
(101, 1, '2024-11-10', '2024-11-20'),
(102, 1, '2024-11-14', '2024-11-18'),
(103, 2, '2024-11-12', '2024-11-19'),
(201, 1, '2024-11-14', '2024-11-20'),
(202, 1, '2024-11-15', '2024-11-17'),
(203, 2, '2024-11-15', '2024-11-17');

INSERT INTO Jornada (cod_jornada, dia, mes, ano) VALUES
(1, 15, 11, 2024),
(2, 16, 11, 2024);

-- Jogos: (num, entradas, salao, hotel, jornada, arbitro)
--  Jogo 1: Carlsen (Noruega, brancas) x Nepomniachtchi (Russia, pretas); arbitro EUA
--  Jogo 2: Mekhitarian (Brasil, brancas) x Nepomniachtchi (Russia, pretas); arbitro EUA
--  Jogo 3: Carlsen (Noruega, pretas) x Mekhitarian (Brasil, brancas); arbitro Russia
--  Jogo 4: Carlsen (Noruega, pretas) x Nepomniachtchi (Russia, brancas); arbitro Brasil
--  Salao 1/hotel 2 e salao 2/hotel 1 nunca recebem dois jogos no mesmo dia.
INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao, cod_hotel, cod_jornada, num_arbitro) VALUES
(1, 450, 1, 1, 1, 201),
(2, 150, 2, 1, 1, 201),
(3, 300, 1, 2, 2, 203),
(4, 180, 2, 1, 2, 202);

INSERT INTO Joga (num_consecutivo, num_associado, cor) VALUES
(1, 101, 'Brancas'),
(1, 103, 'Pretas'),
(2, 102, 'Brancas'),
(2, 103, 'Pretas'),
(3, 101, 'Pretas'),
(3, 102, 'Brancas'),
(4, 101, 'Pretas'),
(4, 103, 'Brancas');

-- Movimentos: todo jogo tem pelo menos um
INSERT INTO Movimento (num_consecutivo, num_ordem, jogada, comentario) VALUES
(1, 1, 'e4', 'Abertura classica das Brancas'),
(1, 2, 'e5', 'Resposta simetrica das Pretas'),
(1, 3, 'Nf3', 'Desenvolvimento do Cavalo'),
(2, 1, 'd4', 'Peao da Dama'),
(2, 2, 'Nf6', 'Defesa Indiana'),
(3, 1, 'c4', 'Abertura inglesa'),
(3, 2, 'e5', 'Resposta central'),
(4, 1, 'Nf3', 'Lance inicial do Cavalo'),
(4, 2, 'd5', 'Resposta classica');

COMMIT;
