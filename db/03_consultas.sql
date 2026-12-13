CREATE OR REPLACE FUNCTION consulta_1(p_ini DATE DEFAULT NULL, p_fim DATE DEFAULT NULL, p_pais VARCHAR DEFAULT NULL)
RETURNS TABLE (hotel VARCHAR, jogos INT)
LANGUAGE sql
STABLE
AS $funcao$
    WITH por_hotel AS (
        SELECT h.nome        AS hotel,
               COUNT(*)::INT AS jogos
        FROM Jogo j
        JOIN Jornada jr ON jr.cod_jornada = j.cod_jornada
        JOIN Hotel h    ON h.cod_hotel = j.cod_hotel
        WHERE (p_ini IS NULL OR make_date(jr.ano, jr.mes, jr.dia) >= p_ini)
          AND (p_fim  IS NULL OR make_date(jr.ano, jr.mes, jr.dia) <= p_fim)
          AND (p_pais IS NULL OR EXISTS (
              SELECT 1
              FROM Joga jo
              JOIN Participante jp ON jp.num_associado = jo.num_associado
              JOIN Pais pp          ON pp.num_pais = jp.num_pais
              WHERE jo.num_consecutivo = j.num_consecutivo
                AND pp.nome = p_pais
          ))
        GROUP BY h.nome
    ),
    ranking AS (
        SELECT hotel, jogos,
               RANK() OVER (ORDER BY jogos DESC) AS posicao
        FROM por_hotel
    )
    SELECT hotel, jogos
    FROM ranking
    WHERE posicao = 1
    ORDER BY hotel
$funcao$;

CREATE OR REPLACE FUNCTION consulta_2(p_pais VARCHAR, p_hotel INT DEFAULT NULL, p_data DATE DEFAULT NULL)
RETURNS TABLE (nome VARCHAR, pais VARCHAR)
LANGUAGE sql
STABLE
AS $funcao$
    SELECT DISTINCT
           concat_ws(' ', a.primeiro_nome, a.nome_meio, a.sobrenome) AS nome,
           pais.nome                                             AS pais
    FROM Jogo j
    JOIN Jornada jr     ON jr.cod_jornada = j.cod_jornada
    JOIN Participante a ON a.num_associado = j.num_arbitro
    JOIN Pais pais       ON pais.num_pais = a.num_pais
    WHERE EXISTS (
        SELECT 1
        FROM Joga jo
        JOIN Participante jp ON jp.num_associado = jo.num_associado
        JOIN Pais pp          ON pp.num_pais = jp.num_pais
        WHERE jo.num_consecutivo = j.num_consecutivo
          AND pp.nome = p_pais
    )
      AND (p_hotel IS NULL OR j.cod_hotel = p_hotel)
      AND (p_data IS NULL OR make_date(jr.ano, jr.mes, jr.dia) = p_data)
    ORDER BY nome, pais
$funcao$;

CREATE OR REPLACE FUNCTION consulta_3(p_pais VARCHAR DEFAULT NULL, p_hotel INT DEFAULT NULL, p_data DATE DEFAULT NULL)
RETURNS TABLE (nome VARCHAR)
LANGUAGE sql
STABLE
AS $funcao$
    SELECT concat_ws(' ', p.primeiro_nome, p.nome_meio, p.sobrenome) AS nome
    FROM Participante p
    JOIN Pais pais_p ON pais_p.num_pais = p.num_pais
    WHERE p.tipo_participante = 'Jogador'
      AND (p_pais IS NULL OR pais_p.nome = p_pais)
      AND EXISTS (
          SELECT 1
          FROM Joga jo
          JOIN Jogo j     ON j.num_consecutivo = jo.num_consecutivo
          JOIN Jornada jr ON jr.cod_jornada = j.cod_jornada
          WHERE jo.num_associado = p.num_associado
            AND (p_hotel IS NULL OR j.cod_hotel = p_hotel)
            AND (p_data IS NULL OR make_date(jr.ano, jr.mes, jr.dia) = p_data)
      )
      AND NOT EXISTS (
          SELECT 1
          FROM Joga jo
          JOIN Jogo j     ON j.num_consecutivo = jo.num_consecutivo
          JOIN Jornada jr ON jr.cod_jornada = j.cod_jornada
          WHERE jo.num_associado = p.num_associado
            AND (p_hotel IS NULL OR j.cod_hotel = p_hotel)
            AND (p_data IS NULL OR make_date(jr.ano, jr.mes, jr.dia) = p_data)
            AND NOT EXISTS (
                SELECT 1
                FROM Hospedagem h
                WHERE h.num_associado = p.num_associado
                  AND h.cod_hotel = j.cod_hotel
                  AND make_date(jr.ano, jr.mes, jr.dia)
                      BETWEEN h.dt_inicio AND h.dt_fim
            )
      )
    ORDER BY nome
$funcao$;

CREATE OR REPLACE FUNCTION consulta_4(p_pais VARCHAR DEFAULT NULL, p_campeonato INT DEFAULT NULL, p_so_historico BOOLEAN DEFAULT FALSE)
RETURNS TABLE (nome VARCHAR)
LANGUAGE sql
STABLE
AS $funcao$
    WITH papeis AS (
        SELECT num_associado, papel_desempenhado AS papel
        FROM Participacao
        WHERE p_campeonato IS NULL OR cod_campeonato = p_campeonato
        UNION
        SELECT num_associado, tipo_participante
        FROM Participante
        WHERE p_so_historico IS NOT TRUE
    )
    SELECT concat_ws(' ', p.primeiro_nome, p.nome_meio, p.sobrenome) AS nome
    FROM Participante p
    JOIN Pais pais_p ON pais_p.num_pais = p.num_pais
    JOIN (
        SELECT num_associado
        FROM papeis
        GROUP BY num_associado
        HAVING COUNT(DISTINCT papel) = 2
    ) duplo ON duplo.num_associado = p.num_associado
    WHERE p_pais IS NULL OR pais_p.nome = p_pais
    ORDER BY nome
$funcao$;

CREATE OR REPLACE FUNCTION consulta_5(p_hotel INT DEFAULT NULL,
                                      p_ini   DATE DEFAULT NULL,
                                      p_fim   DATE DEFAULT NULL)
RETURNS TABLE (
    jogo          INT,
    data          DATE,
    hotel         VARCHAR,
    salao         VARCHAR,
    brancas       VARCHAR,
    pais_brancas  VARCHAR,
    pretas        VARCHAR,
    pais_pretas   VARCHAR,
    arbitro       VARCHAR,
    pais_arbitro  VARCHAR
)
LANGUAGE sql
STABLE
AS $funcao$
    SELECT j.num_consecutivo                                    AS jogo,
           make_date(jr.ano, jr.mes, jr.dia)                    AS data,
           h.nome                                               AS hotel,
           s.nome                                               AS salao,
           concat_ws(' ', pb.primeiro_nome, pb.nome_meio, pb.sobrenome) AS brancas,
           paisb.nome                                           AS pais_brancas,
           concat_ws(' ', pp.primeiro_nome, pp.nome_meio, pp.sobrenome) AS pretas,
           paisp.nome                                           AS pais_pretas,
           concat_ws(' ', a.primeiro_nome, a.nome_meio, a.sobrenome)     AS arbitro,
           paisa.nome                                           AS pais_arbitro
    FROM Jogo j
    JOIN Jornada jr     ON jr.cod_jornada = j.cod_jornada
    JOIN Salao s        ON s.cod_salao = j.cod_salao AND s.cod_hotel = j.cod_hotel
    JOIN Hotel h        ON h.cod_hotel = j.cod_hotel
    JOIN Participante a ON a.num_associado = j.num_arbitro
    JOIN Pais paisa     ON paisa.num_pais = a.num_pais
    JOIN Joga jb        ON jb.num_consecutivo = j.num_consecutivo AND jb.cor = 'Brancas'
    JOIN Participante pb ON pb.num_associado = jb.num_associado
    JOIN Pais paisb     ON paisb.num_pais = pb.num_pais
    JOIN Joga jp        ON jp.num_consecutivo = j.num_consecutivo AND jp.cor = 'Pretas'
    JOIN Participante pp ON pp.num_associado = jp.num_associado
    JOIN Pais paisp     ON paisp.num_pais = pp.num_pais
    WHERE (p_hotel IS NULL OR j.cod_hotel = p_hotel)
      AND (p_ini IS NULL OR make_date(jr.ano, jr.mes, jr.dia) >= p_ini)
      AND (p_fim IS NULL OR make_date(jr.ano, jr.mes, jr.dia) <= p_fim)
    ORDER BY hotel, data, salao, jogo
$funcao$;
