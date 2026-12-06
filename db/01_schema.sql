-- ============================================================================
-- 01_schema.sql: tabelas, chaves e CHECK
-- Responsável: Frente 1.
--
-- VERSÃO INICIAL: é o script corrigido da Parte 2 (parte2_ddl_corrigido.sql),
-- colocado aqui para que as outras frentes já tenham um banco para usar.
-- Pendente (Frente 1): coluna "nome" em Salao e UNIQUE (num_consecutivo, cor)
-- em Joga. O esquema congela na segunda, 07/12.
-- ============================================================================

-- ============================================================================
-- Projeto logico e DDL - Campeonato Mundial de Xadrez (Genios Nerds da EACH-USP)
-- Versao corrigida da Parte 2
-- SQL padrao: compativel com MySQL 8.0.16+ e PostgreSQL (CHECK e FK sao aplicados).
-- Ordem de criacao: tabelas referenciadas antes das que as referenciam.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Entidades fortes e independentes
-- ----------------------------------------------------------------------------

-- Pais: numero consecutivo pela ordem alfabetica do nome
CREATE TABLE Pais (
    num_pais           INT          NOT NULL,
    nome               VARCHAR(25)  NOT NULL,
    qtd_clubes_xadrez  INT          NOT NULL DEFAULT 0,
    CONSTRAINT pk_pais PRIMARY KEY (num_pais),
    CONSTRAINT uq_pais_nome UNIQUE (nome),
    CONSTRAINT ck_pais_clubes CHECK (qtd_clubes_xadrez >= 0)
);

-- Hotel: cod_hotel e identificador artificial (nome nao e chave natural)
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

-- MeioTransmissao: catalogo padronizado de meios de transmissao
CREATE TABLE MeioTransmissao (
    cod_meio             INT         NOT NULL,
    tipo_meio_transmissao VARCHAR(50) NOT NULL,
    CONSTRAINT pk_meio_transmissao PRIMARY KEY (cod_meio),
    CONSTRAINT uq_meio_tipo UNIQUE (tipo_meio_transmissao)
);

-- Jornada: data de uma rodada. cod_jornada e artificial porque
-- pode haver mais de uma jornada na mesma data.
CREATE TABLE Jornada (
    cod_jornada  INT NOT NULL,
    dia          INT NOT NULL,
    mes          INT NOT NULL,
    ano          INT NOT NULL,
    CONSTRAINT pk_jornada PRIMARY KEY (cod_jornada),
    CONSTRAINT ck_jornada_dia CHECK (dia BETWEEN 1 AND 31),
    CONSTRAINT ck_jornada_mes CHECK (mes BETWEEN 1 AND 12),
    CONSTRAINT ck_jornada_ano CHECK (ano >= 2000)
);

-- CampeonatoParticipado: historico de campeonatos anteriores
CREATE TABLE CampeonatoParticipado (
    cod_campeonato  INT         NOT NULL,
    nome            VARCHAR(50) NOT NULL,
    CONSTRAINT pk_campeonato_participado PRIMARY KEY (cod_campeonato)
);

-- ----------------------------------------------------------------------------
-- 2. Entidades dependentes / com chave composta
-- ----------------------------------------------------------------------------

-- Salao: entidade fraca de Hotel (identificada por cod_salao + cod_hotel)
CREATE TABLE Salao (
    cod_salao  INT NOT NULL,
    cod_hotel  INT NOT NULL,
    capacidade INT NOT NULL,
    CONSTRAINT pk_salao PRIMARY KEY (cod_salao, cod_hotel),
    CONSTRAINT fk_salao_hotel FOREIGN KEY (cod_hotel) REFERENCES Hotel (cod_hotel)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_salao_capacidade CHECK (capacidade > 0)
);

-- Participante: especializacao disjunta (Jogador / Arbitro) implementada
-- em tabela unica, com discriminador tipo_participante.
-- nivel_jogo e NULL para arbitros; obrigatorio para jogadores (ver CHECK).
CREATE TABLE Participante (
    num_associado    INT          NOT NULL,
    primeiro_nome    VARCHAR(25)  NOT NULL,
    nome_meio        VARCHAR(25),
    sobrenome        VARCHAR(25),
    num_pais         INT          NOT NULL,
    nivel_jogo       INT,
    tipo_participante VARCHAR(10) NOT NULL,
    telefone_contato VARCHAR(15),
    num              VARCHAR(10),
    estado           CHAR(2),
    cep              CHAR(8),
    cidade           VARCHAR(50),
    logradouro       VARCHAR(100),
    bairro           VARCHAR(50),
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

-- Jogo: entidade forte. Pertence a uma jornada, e celebrada em um salao
-- e tem exatamente um arbitro (relacao Arbitra).
-- RESTRICT no arbitro: apagar o arbitro nao deve apagar o jogo.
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

-- Hospedagem: Participante x Hotel (N:M, com datas)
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

-- Participacao: historico de Participante em CampeonatoParticipado (N:M)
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

-- Joga: Participante x Jogo (N:M), com a cor da peca.
-- RESTRICT no participante: apagar um jogador em cascata deixaria o jogo
-- com um so jogador, violando a regra de dois jogadores por jogo.
CREATE TABLE Joga (
    num_consecutivo INT         NOT NULL,
    num_associado   INT         NOT NULL,
    cor             VARCHAR(10) NOT NULL,
    CONSTRAINT pk_joga PRIMARY KEY (num_consecutivo, num_associado),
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
-- Restricoes que NAO cabem em CHECK/FK (serao tratadas na Parte 3 com triggers):
--  * Exatamente dois jogadores por jogo (Joga)
--  * Arbitro nao pode arbitrar jogador do mesmo pais (Jogo.num_arbitro x Joga)
--  * Todo participante em ao menos um jogo; todo jogo com ao menos um movimento
--  * Todo salao com ao menos um jogo (cardinalidade (1,n) de Salao em Celebra)
--  * Entradas vendidas nao excedem a capacidade do salao (Jogo x Salao)
--  * Uma sala, um jogo por dia (Jogo x Jornada)
--  * Num_arbitro deve ser de tipo 'Arbitro' e Joga so para tipo 'Jogador'
-- ============================================================================
