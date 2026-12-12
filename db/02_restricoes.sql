-- ============================================================================
-- 02_restricoes.sql: funções de trigger e triggers
-- Responsáveis: Frente 3 (R1, R3, R5, salão com jogo) e Frente 4 (R2, R4, R6,
-- R7, coerência de tipos).
--
-- Combinados:
--   * Todo erro no formato: RAISE EXCEPTION 'R<n>: <mensagem em português>';
--   * Regras de "pelo menos" / "exatamente" usam trigger adiado:
--     CREATE CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED
--   * Cada restrição numa seção própria, com um comentário dizendo o que ela
--     garante e por que foi feita assim.
-- ============================================================================
-- ============================================================================
-- FRENTE 4: R2, R4, R6, R7 e coerência de tipos
--
-- Uma regra pode ser quebrada por mais de um comando, em mais de uma tabela.
-- Por isso cada regra tem UMA função que confere a condição e um trigger para
-- cada tabela por onde a violação pode entrar.
--
-- Os triggers são imediatos (não adiados): o erro sai no próprio comando.
-- As conferências são AFTER, para enxergar a linha já gravada (inclusive num
-- UPDATE de várias linhas). A coerência de tipos é BEFORE, para ser
-- verificada antes das outras regras.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Coerência de tipos: num_arbitro é sempre 'Arbitro'; Joga só tem 'Jogador'.
-- Não cabe em CHECK porque o tipo está em outra tabela (Participante).
-- Se o participante não existir, quem recusa é a chave estrangeira.
-- ----------------------------------------------------------------------------
CREATE FUNCTION f4_tipo_arbitro() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM Participante
               WHERE num_associado = NEW.num_arbitro
                 AND tipo_participante <> 'Arbitro') THEN
        RAISE EXCEPTION 'Tipo: o participante % não é árbitro e não pode arbitrar o jogo %',
            NEW.num_arbitro, NEW.num_consecutivo;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_tipo_arbitro
    BEFORE INSERT OR UPDATE OF num_arbitro ON Jogo
    FOR EACH ROW EXECUTE FUNCTION f4_tipo_arbitro();

CREATE FUNCTION f4_tipo_jogador() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM Participante
               WHERE num_associado = NEW.num_associado
                 AND tipo_participante <> 'Jogador') THEN
        RAISE EXCEPTION 'Tipo: o participante % não é jogador e não pode jogar o jogo %',
            NEW.num_associado, NEW.num_consecutivo;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_tipo_jogador
    BEFORE INSERT OR UPDATE OF num_associado ON Joga
    FOR EACH ROW EXECUTE FUNCTION f4_tipo_jogador();

-- Mudar o tipo de quem já joga ou já arbitra também quebraria a regra.
CREATE FUNCTION f4_tipo_participante() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.tipo_participante <> 'Jogador'
       AND EXISTS (SELECT 1 FROM Joga WHERE num_associado = OLD.num_associado) THEN
        RAISE EXCEPTION 'Tipo: o participante % tem jogos como jogador e não pode deixar de ser jogador',
            OLD.num_associado;
    END IF;
    IF NEW.tipo_participante <> 'Arbitro'
       AND EXISTS (SELECT 1 FROM Jogo WHERE num_arbitro = OLD.num_associado) THEN
        RAISE EXCEPTION 'Tipo: o participante % arbitra jogos e não pode deixar de ser árbitro',
            OLD.num_associado;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_tipo_participante
    BEFORE UPDATE OF tipo_participante ON Participante
    FOR EACH ROW EXECUTE FUNCTION f4_tipo_participante();

-- ----------------------------------------------------------------------------
-- R2: o árbitro não arbitra jogo com jogador do mesmo país que ele.
-- Caminhos da violação: entrar/trocar um jogador (Joga), trocar o árbitro
-- (Jogo) e trocar o país de um jogador ou de um árbitro (Participante).
-- ----------------------------------------------------------------------------
CREATE FUNCTION f4_verifica_r2(p_jogo INT) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
    v_jogador INT;
    v_arbitro INT;
BEGIN
    SELECT jogador.num_associado, arbitro.num_associado
      INTO v_jogador, v_arbitro
      FROM Jogo j
      JOIN Participante arbitro ON arbitro.num_associado = j.num_arbitro
      JOIN Joga ja              ON ja.num_consecutivo = j.num_consecutivo
      JOIN Participante jogador ON jogador.num_associado = ja.num_associado
     WHERE j.num_consecutivo = p_jogo
       AND jogador.num_pais = arbitro.num_pais
     LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION 'R2: no jogo %, o árbitro % e o jogador % são do mesmo país',
            p_jogo, v_arbitro, v_jogador;
    END IF;
END;
$$;

-- Serve para Joga e Jogo: as duas têm a coluna num_consecutivo.
CREATE FUNCTION f4_r2_por_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f4_verifica_r2(NEW.num_consecutivo);
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r2_joga
    AFTER INSERT OR UPDATE ON Joga
    FOR EACH ROW EXECUTE FUNCTION f4_r2_por_jogo();

CREATE TRIGGER trg_r2_jogo
    AFTER UPDATE OF num_arbitro ON Jogo
    FOR EACH ROW EXECUTE FUNCTION f4_r2_por_jogo();

CREATE FUNCTION f4_r2_participante() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- Todos os jogos em que a pessoa aparece, como jogador ou como árbitro.
    PERFORM f4_verifica_r2(jogos.num_consecutivo)
       FROM (SELECT num_consecutivo FROM Joga WHERE num_associado = NEW.num_associado
             UNION
             SELECT num_consecutivo FROM Jogo WHERE num_arbitro = NEW.num_associado) AS jogos;
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r2_participante
    AFTER UPDATE OF num_pais ON Participante
    FOR EACH ROW EXECUTE FUNCTION f4_r2_participante();

-- ----------------------------------------------------------------------------
-- R4: as entradas vendidas não passam da capacidade do salão (igual pode).
-- Não cabe em CHECK porque a capacidade está em Salao.
-- O FOR NO KEY UPDATE trava a linha do salão até o fim da transação, para que
-- duas transações ao mesmo tempo não passem juntas pela conferência.
-- ----------------------------------------------------------------------------
CREATE FUNCTION f4_r4_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_capacidade INT;
BEGIN
    SELECT capacidade INTO v_capacidade
      FROM Salao
     WHERE cod_salao = NEW.cod_salao AND cod_hotel = NEW.cod_hotel
       FOR NO KEY UPDATE;

    IF NEW.qtd_entradas_vendidas > v_capacidade THEN
        RAISE EXCEPTION 'R4: o jogo % tem % entradas vendidas, mas o salão comporta %',
            NEW.num_consecutivo, NEW.qtd_entradas_vendidas, v_capacidade;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r4_jogo
    AFTER INSERT OR UPDATE OF qtd_entradas_vendidas, cod_salao, cod_hotel ON Jogo
    FOR EACH ROW EXECUTE FUNCTION f4_r4_jogo();

CREATE FUNCTION f4_r4_salao() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_jogo     INT;
    v_entradas INT;
BEGIN
    SELECT num_consecutivo, qtd_entradas_vendidas INTO v_jogo, v_entradas
      FROM Jogo
     WHERE cod_salao = NEW.cod_salao AND cod_hotel = NEW.cod_hotel
       AND qtd_entradas_vendidas > NEW.capacidade
     ORDER BY qtd_entradas_vendidas DESC
     LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION 'R4: capacidade % é menor que as % entradas já vendidas no jogo %',
            NEW.capacidade, v_entradas, v_jogo;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r4_salao
    AFTER UPDATE OF capacidade ON Salao
    FOR EACH ROW EXECUTE FUNCTION f4_r4_salao();
    
-- ----------------------------------------------------------------------------
-- R6: um jogador não joga contra si mesmo.
-- Não precisa de trigger: a chave primária pk_joga (num_consecutivo,
-- num_associado) já impede o mesmo participante duas vezes no mesmo jogo.
-- O erro é de chave duplicada (unique_violation). Teste em tests/test_r6_*.py.
-- ----------------------------------------------------------------------------
-- ----------------------------------------------------------------------------
-- R7: cada salão recebe no máximo um jogo por dia.
-- É trigger, e não UNIQUE (salão, jornada), porque duas jornadas diferentes
-- podem ter a mesma data: o que vale é a data da jornada.
-- Caminhos da violação: criar ou mover um jogo (Jogo) e mudar a data de uma
-- jornada (Jornada).
-- ----------------------------------------------------------------------------
CREATE FUNCTION f4_verifica_r7(p_jogo INT) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
    v_outro INT;
    v_data  DATE;
BEGIN
    -- Trava o salão: duas transações não agendam nele ao mesmo tempo.
    PERFORM 1
       FROM Salao s
       JOIN Jogo j ON j.cod_salao = s.cod_salao AND j.cod_hotel = s.cod_hotel
      WHERE j.num_consecutivo = p_jogo
        FOR NO KEY UPDATE OF s;

    SELECT outro.num_consecutivo, make_date(jo.ano, jo.mes, jo.dia)
      INTO v_outro, v_data
      FROM Jogo este
      JOIN Jornada je   ON je.cod_jornada = este.cod_jornada
      JOIN Jogo outro   ON outro.cod_salao = este.cod_salao
                       AND outro.cod_hotel = este.cod_hotel
                       AND outro.num_consecutivo <> este.num_consecutivo
      JOIN Jornada jo   ON jo.cod_jornada = outro.cod_jornada
     WHERE este.num_consecutivo = p_jogo
       AND (jo.ano, jo.mes, jo.dia) = (je.ano, je.mes, je.dia)
     LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION 'R7: os jogos % e % estão no mesmo salão no dia %',
            p_jogo, v_outro, to_char(v_data, 'DD/MM/YYYY');
    END IF;
END;
$$;

CREATE FUNCTION f4_r7_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f4_verifica_r7(NEW.num_consecutivo);
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r7_jogo
    AFTER INSERT OR UPDATE OF cod_salao, cod_hotel, cod_jornada ON Jogo
    FOR EACH ROW EXECUTE FUNCTION f4_r7_jogo();

CREATE FUNCTION f4_r7_jornada() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f4_verifica_r7(num_consecutivo)
       FROM Jogo
      WHERE cod_jornada = NEW.cod_jornada;
    RETURN NULL;
END;
$$;

CREATE TRIGGER trg_r7_jornada
    AFTER UPDATE OF dia, mes, ano ON Jornada
    FOR EACH ROW EXECUTE FUNCTION f4_r7_jornada();