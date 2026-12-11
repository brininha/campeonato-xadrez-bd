-- ============================================================================
-- 01_schema.sql: tabelas, chaves e CHECK
-- Campeonato Mundial de Xadrez (Gênios Nerds da EACH-USP) - Parte 3
-- Responsável: Frente 1. SGBD: PostgreSQL 16.
--
-- Parte do script corrigido da Parte 2. Mudanças da Parte 3:
--   * Salao ganha a coluna nome (a consulta 5 ordena por nome do salão),
--     única dentro de cada hotel.
--   * Joga ganha UNIQUE (num_consecutivo, cor): no máximo uma peça de cada
--     cor por jogo. Junto com a R1 (exatamente dois jogadores), cada jogo
--     fica com um jogador de Brancas e um de Pretas.
--   * Jornada ganha um CHECK de data válida: dia, mês e ano continuam
--     separados, mas 31/02 é recusado (as consultas montam a data com
--     make_date, que daria erro numa data inválida).
--
-- Ordem de criação: tabelas referenciadas antes das que as referenciam.
-- Regras que não cabem em CHECK/FK ficam em 02_restricoes.sql (triggers).
--
-- ESQUEMA CONGELADO: qualquer mudança aqui precisa vir, no mesmo pull
-- request, com o ajuste do seed, das consultas e dos testes afetados.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Entidades fortes e independentes
-- ----------------------------------------------------------------------------

-- Pais: número consecutivo pela ordem alfabética do nome
CREATE TABLE Pais (
    num_pais           INT          NOT NULL,
    nome               VARCHAR(25)  NOT NULL,
    qtd_clubes_xadrez  INT          NOT NULL DEFAULT 0,
    CONSTRAINT pk_pais PRIMARY KEY (num_pais),
    CONSTRAINT uq_pais_nome UNIQUE (nome),
    CONSTRAINT ck_pais_clubes CHECK (qtd_clubes_xadrez >= 0)
);

-- Hotel: cod_hotel é identificador artificial (nome não é chave natural)
CREATE TABLE Hotel (
    cod_hotel        INT          NOT NULL,
    nome             VARCHAR(50)  NOT NULL,
    telefone_contato VARCHAR(15),
    num              VARCHAR(10),
    estado           CHAR(2),
    cep              CHAR(8),
    cidade           VARCHAR(50),
    logradouro       VARCHAR(100),
    bairro           VARCHAR(50),
    CONSTRAINT pk_hotel PRIMARY KEY (cod_hotel)
);

-- MeioTransmissao: catálogo padronizado de meios de transmissão
CREATE TABLE MeioTransmissao (
    cod_meio              INT         NOT NULL,
    tipo_meio_transmissao VARCHAR(50) NOT NULL,
    CONSTRAINT pk_meio_transmissao PRIMARY KEY (cod_meio),
    CONSTRAINT uq_meio_tipo UNIQUE (tipo_meio_transmissao)
);

-- Jornada: data de uma rodada. cod_jornada é artificial porque pode haver
-- mais de uma jornada na mesma data. A data fica em três colunas (como no
-- modelo); quem precisa dela como DATE usa make_date(ano, mes, dia).
CREATE TABLE Jornada (
    cod_jornada  INT NOT NULL,
    dia          INT NOT NULL,
    mes          INT NOT NULL,
    ano          INT NOT NULL,
    CONSTRAINT pk_jornada PRIMARY KEY (cod_jornada),
    CONSTRAINT ck_jornada_dia CHECK (dia BETWEEN 1 AND 31),
    CONSTRAINT ck_jornada_mes CHECK (mes BETWEEN 1 AND 12),
    CONSTRAINT ck_jornada_ano CHECK (ano >= 2000),
    -- make_date dá erro em datas que não existem (ex.: 31/02), então a
    -- inserção é recusada.
    CONSTRAINT ck_jornada_data_valida CHECK (make_date(ano, mes, dia) IS NOT NULL)
);

-- CampeonatoParticipado: histórico de campeonatos anteriores
CREATE TABLE CampeonatoParticipado (
    cod_campeonato  INT         NOT NULL,
    nome            VARCHAR(50) NOT NULL,
    CONSTRAINT pk_campeonato_participado PRIMARY KEY (cod_campeonato)
);

-- ----------------------------------------------------------------------------
-- 2. Entidades dependentes / com chave composta
-- ----------------------------------------------------------------------------

-- Salao: entidade fraca de Hotel (identificada por cod_salao + cod_hotel).
-- Dois hotéis podem ter salões com o mesmo código e até o mesmo nome; dentro
-- de um hotel, o nome é único.
CREATE TABLE Salao (
    cod_salao  INT         NOT NULL,
    cod_hotel  INT         NOT NULL,
    nome       VARCHAR(50) NOT NULL,
    capacidade INT         NOT NULL,
    CONSTRAINT pk_salao PRIMARY KEY (cod_salao, cod_hotel),
    CONSTRAINT fk_salao_hotel FOREIGN KEY (cod_hotel) REFERENCES Hotel (cod_hotel)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT uq_salao_nome UNIQUE (cod_hotel, nome),
    CONSTRAINT ck_salao_capacidade CHECK (capacidade > 0)
);

-- Participante: especialização disjunta (Jogador / Arbitro) implementada
-- em tabela única, com discriminador tipo_participante.
-- nivel_jogo é NULL para árbitros e obrigatório para jogadores (ver CHECK).
CREATE TABLE Participante (
    num_associado     INT          NOT NULL,
    primeiro_nome     VARCHAR(25)  NOT NULL,
    nome_meio         VARCHAR(25),
    sobrenome         VARCHAR(25),
    num_pais          INT          NOT NULL,
    nivel_jogo        INT,
    tipo_participante VARCHAR(10)  NOT NULL,
    telefone_contato  VARCHAR(15),
    num               VARCHAR(10),
    estado            CHAR(2),
    cep               CHAR(8),
    cidade            VARCHAR(50),
    logradouro        VARCHAR(100),
    bairro            VARCHAR(50),
    CONSTRAINT pk_participante PRIMARY KEY (num_associado),
    CONSTRAINT fk_participante_pais FOREIGN KEY (num_pais) REFERENCES Pais (num_pais)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_participante_tipo CHECK (tipo_participante IN ('Jogador', 'Arbitro')),
    CONSTRAINT ck_participante_nivel CHECK (nivel_jogo IS NULL OR nivel_jogo BETWEEN 1 AND 10),
    CONSTRAINT ck_participante_nivel_tipo CHECK (
        (tipo_participante = 'Jogador' AND nivel_jogo IS NOT NULL)
        OR (tipo_participante = 'Arbitro' AND nivel_jogo IS NULL)
    )
);

-- Jogo: entidade forte. Pertence a uma jornada, é celebrado em um salão e
-- tem exatamente um árbitro (relação Arbitra).
-- RESTRICT no árbitro: apagar o árbitro não deve apagar o jogo.
CREATE TABLE Jogo (
    num_consecutivo        INT NOT NULL,
    qtd_entradas_vendidas  INT NOT NULL DEFAULT 0,
    cod_salao              INT NOT NULL,
    cod_hotel              INT NOT NULL,
    cod_jornada            INT NOT NULL,
    num_arbitro            INT NOT NULL,
    CONSTRAINT pk_jogo PRIMARY KEY (num_consecutivo),
    CONSTRAINT fk_jogo_salao FOREIGN KEY (cod_salao, cod_hotel)
        REFERENCES Salao (cod_salao, cod_hotel)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_jogo_jornada FOREIGN KEY (cod_jornada) REFERENCES Jornada (cod_jornada)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_jogo_arbitro FOREIGN KEY (num_arbitro) REFERENCES Participante (num_associado)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_jogo_entradas CHECK (qtd_entradas_vendidas >= 0)
);

-- ----------------------------------------------------------------------------
-- 3. Relacionamentos
-- ----------------------------------------------------------------------------

-- Hospedagem: Participante x Hotel (N:M, com datas). As datas são inclusivas:
-- quem fica de 14 a 16 está hospedado nos dias 14, 15 e 16.
CREATE TABLE Hospedagem (
    num_associado INT  NOT NULL,
    cod_hotel     INT  NOT NULL,
    dt_inicio     DATE NOT NULL,
    dt_fim        DATE NOT NULL,
    CONSTRAINT pk_hospedagem PRIMARY KEY (num_associado, cod_hotel),
    CONSTRAINT fk_hospedagem_participante FOREIGN KEY (num_associado)
        REFERENCES Participante (num_associado) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_hospedagem_hotel FOREIGN KEY (cod_hotel)
        REFERENCES Hotel (cod_hotel) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_hospedagem_datas CHECK (dt_fim >= dt_inicio)
);

-- Participacao: histórico de Participante em CampeonatoParticipado (N:M)
CREATE TABLE Participacao (
    num_associado      INT         NOT NULL,
    cod_campeonato     INT         NOT NULL,
    papel_desempenhado VARCHAR(20) NOT NULL,
    CONSTRAINT pk_participacao PRIMARY KEY (num_associado, cod_campeonato),
    CONSTRAINT fk_participacao_participante FOREIGN KEY (num_associado)
        REFERENCES Participante (num_associado) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_participacao_campeonato FOREIGN KEY (cod_campeonato)
        REFERENCES CampeonatoParticipado (cod_campeonato) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_participacao_papel CHECK (papel_desempenhado IN ('Jogador', 'Arbitro'))
);

-- TransmissaoSalao: Salao x MeioTransmissao (N:M)
CREATE TABLE TransmissaoSalao (
    cod_meio   INT NOT NULL,
    cod_salao  INT NOT NULL,
    cod_hotel  INT NOT NULL,
    CONSTRAINT pk_transmissao_salao PRIMARY KEY (cod_meio, cod_salao, cod_hotel),
    CONSTRAINT fk_transmissao_salao FOREIGN KEY (cod_salao, cod_hotel)
        REFERENCES Salao (cod_salao, cod_hotel) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_transmissao_meio FOREIGN KEY (cod_meio)
        REFERENCES MeioTransmissao (cod_meio) ON DELETE CASCADE ON UPDATE CASCADE
);

-- Joga: Participante x Jogo (N:M), com a cor da peça.
--   * PK (jogo, participante): o mesmo jogador não entra duas vezes no mesmo
--     jogo, o que já resolve a R6 (jogador contra si mesmo).
--   * UNIQUE (jogo, cor): no máximo um jogador de cada cor por jogo.
-- RESTRICT no participante: apagar um jogador em cascata deixaria o jogo
-- com um só jogador, violando a regra de dois jogadores por jogo.
CREATE TABLE Joga (
    num_consecutivo INT         NOT NULL,
    num_associado   INT         NOT NULL,
    cor             VARCHAR(10) NOT NULL,
    CONSTRAINT pk_joga PRIMARY KEY (num_consecutivo, num_associado),
    CONSTRAINT uq_joga_cor UNIQUE (num_consecutivo, cor),
    CONSTRAINT fk_joga_jogo FOREIGN KEY (num_consecutivo) REFERENCES Jogo (num_consecutivo)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_joga_participante FOREIGN KEY (num_associado)
        REFERENCES Participante (num_associado) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_joga_cor CHECK (cor IN ('Brancas', 'Pretas'))
);

-- Movimento: entidade fraca de Jogo (identificada por num_consecutivo + num_ordem)
CREATE TABLE Movimento (
    num_consecutivo INT          NOT NULL,
    num_ordem       INT          NOT NULL,
    jogada          VARCHAR(50)  NOT NULL,
    comentario      VARCHAR(255),
    CONSTRAINT pk_movimento PRIMARY KEY (num_consecutivo, num_ordem),
    CONSTRAINT fk_movimento_jogo FOREIGN KEY (num_consecutivo) REFERENCES Jogo (num_consecutivo)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_movimento_ordem CHECK (num_ordem >= 1)
);

-- ============================================================================
-- Regras que NÃO cabem em CHECK/FK (triggers em 02_restricoes.sql):
--  R1  Exatamente dois jogadores por jogo (Joga)                  Frente 3
--  R2  Árbitro não arbitra jogador do mesmo país                  Frente 4
--  R3  Todo participante em ao menos um jogo                      Frente 3
--  R4  Entradas vendidas não excedem a capacidade do salão        Frente 4
--  R5  Todo jogo com ao menos um movimento                        Frente 3
--  R6  Jogador não joga contra si mesmo (já garantida pela PK de Joga)
--  R7  Um jogo por dia em cada salão (Jogo x Jornada)             Frente 4
--  Extra: todo salão com ao menos um jogo (Salão (1,n) em Celebra)  Frente 3
--  Extra: num_arbitro só de tipo 'Arbitro'; Joga só de tipo 'Jogador'  Frente 4
-- ============================================================================
