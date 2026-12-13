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

-- ============================================================================
-- FRENTE 3: R1, R3, R5 e salão com jogo (restrições de cardinalidade)
--
-- São regras de "exatamente" / "pelo menos" entre tabelas diferentes, elas contam
-- linhas de uma tabela para cada linha de outra. Não cabem em CHECK (que só
-- enxerga a própria linha) nem em FK (que garante que o pai existe, mas não
-- que o pai tem filhos).
--
-- Também não dá para conferi-las a cada comando, pois um Jogo nasce sem jogadores
-- e sem movimento, e só fica completo alguns INSERT depois. Por isso os
-- triggers são CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED: rodam no
-- COMMIT, com a transação inteira à vista (Jogo + 2 Joga + Movimento).
--
-- Cada regra tem UMA função que confere a
-- condição e um trigger para cada tabela por onde a violação pode entrar.
--
-- ON DELETE CASCADE: apagar um Jogo apaga os Joga e os Movimento dele, e
-- apagar um Salao apaga os Jogo dele. Os triggers dos filhos disparam nessas
-- exclusões, mas no COMMIT o pai já não existe. Toda função de conferência
-- começa perguntando se o pai (Jogo, Participante ou Salao) AINDA EXISTE; se
-- não existe, não há o que exigir dele e nada é lançado.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- R1: todo jogo tem exatamente dois jogadores.
-- Parte A (imediata): o 3º jogador é recusado no próprio comando. O "máximo"
--   pode ser conferido na hora, porque nenhuma transação válida passa por um
--   estado com três jogadores no mesmo jogo.
-- Parte B (adiada): o "mínimo" só pode ser conferido no COMMIT. Confere
--   COUNT(*) = 2 em todo jogo criado ou que teve jogador incluído, removido
--   ou movido na transação.
-- A cor (uma Brancas e uma Pretas) fica por conta de uq_joga_cor e ck_joga_cor.
-- ----------------------------------------------------------------------------
CREATE FUNCTION f3_r1_terceiro_jogador() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- UPDATE que não muda o jogo não acrescenta jogador a ninguém.
    IF TG_OP = 'UPDATE' AND NEW.num_consecutivo = OLD.num_consecutivo THEN
        RETURN NEW;
    END IF;

    -- Trava o jogo: duas transações não acrescentam jogador nele ao mesmo tempo.
    PERFORM 1 FROM Jogo WHERE num_consecutivo = NEW.num_consecutivo
        FOR NO KEY UPDATE;

    IF (SELECT count(*) FROM Joga WHERE num_consecutivo = NEW.num_consecutivo) >= 2 THEN
        RAISE EXCEPTION 'R1: o jogo % já tem dois jogadores e não aceita o participante %',
            NEW.num_consecutivo, NEW.num_associado;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_r1_terceiro_jogador
    BEFORE INSERT OR UPDATE OF num_consecutivo ON Joga
    FOR EACH ROW EXECUTE FUNCTION f3_r1_terceiro_jogador();

CREATE FUNCTION f3_verifica_r1(p_jogo INT) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
    v_jogadores INT;
BEGIN
    -- Jogo apagado (os Joga foram junto, em cascata): nada a exigir.
    IF NOT EXISTS (SELECT 1 FROM Jogo WHERE num_consecutivo = p_jogo) THEN
        RETURN;
    END IF;

    SELECT count(*) INTO v_jogadores FROM Joga WHERE num_consecutivo = p_jogo;

    IF v_jogadores <> 2 THEN
        RAISE EXCEPTION 'R1: o jogo % tem % jogador(es); todo jogo precisa de exatamente 2',
            p_jogo, v_jogadores;
    END IF;
END;
$$;

-- Serve para Jogo e Joga: as duas têm a coluna num_consecutivo.
CREATE FUNCTION f3_r1_por_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP <> 'INSERT' THEN
        PERFORM f3_verifica_r1(OLD.num_consecutivo);
    END IF;
    IF TG_OP <> 'DELETE' THEN
        PERFORM f3_verifica_r1(NEW.num_consecutivo);
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r1_jogo
    AFTER INSERT ON Jogo
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r1_por_jogo();

CREATE CONSTRAINT TRIGGER trg_r1_joga
    AFTER INSERT OR DELETE OR UPDATE OF num_consecutivo ON Joga
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r1_por_jogo();

-- ----------------------------------------------------------------------------
-- R3: todo participante participa de pelo menos um jogo (o jogador em Joga,
-- o árbitro como num_arbitro de Jogo).
-- Caminhos da violação: cadastrar um participante (Participante), tirar ou
-- trocar o jogador de um jogo (Joga) e apagar um jogo ou trocar o árbitro
-- dele (Jogo). Apagar um Jogo apaga os Joga em cascata, e o trigger de Joga
-- confere cada jogador que estava nele.
-- ----------------------------------------------------------------------------
CREATE FUNCTION f3_verifica_r3(p_participante INT) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    -- Participante apagado ou renumerado: nada a exigir do número antigo.
    IF NOT EXISTS (SELECT 1 FROM Participante WHERE num_associado = p_participante) THEN
        RETURN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM Joga WHERE num_associado = p_participante)
       AND NOT EXISTS (SELECT 1 FROM Jogo WHERE num_arbitro = p_participante) THEN
        RAISE EXCEPTION 'R3: o participante % não participa de nenhum jogo',
            p_participante;
    END IF;
END;
$$;

CREATE FUNCTION f3_r3_participante() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_r3(NEW.num_associado);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r3_participante
    AFTER INSERT ON Participante
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r3_participante();

CREATE FUNCTION f3_r3_joga() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_r3(OLD.num_associado);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r3_joga
    AFTER DELETE OR UPDATE OF num_associado ON Joga
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r3_joga();

CREATE FUNCTION f3_r3_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_r3(OLD.num_arbitro);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r3_jogo
    AFTER DELETE OR UPDATE OF num_arbitro ON Jogo
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r3_jogo();

-- ----------------------------------------------------------------------------
-- R5: todo jogo tem pelo menos um movimento.
-- Caminhos da violação: criar um jogo (Jogo) e apagar ou mover para outro
-- jogo um movimento (Movimento).
-- ----------------------------------------------------------------------------
CREATE FUNCTION f3_verifica_r5(p_jogo INT) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    -- Jogo apagado (os Movimento foram junto, em cascata): nada a exigir.
    IF NOT EXISTS (SELECT 1 FROM Jogo WHERE num_consecutivo = p_jogo) THEN
        RETURN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM Movimento WHERE num_consecutivo = p_jogo) THEN
        RAISE EXCEPTION 'R5: o jogo % não tem nenhum movimento', p_jogo;
    END IF;
END;
$$;

CREATE FUNCTION f3_r5_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_r5(NEW.num_consecutivo);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r5_jogo
    AFTER INSERT ON Jogo
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r5_jogo();

CREATE FUNCTION f3_r5_movimento() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_r5(OLD.num_consecutivo);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_r5_movimento
    AFTER DELETE OR UPDATE OF num_consecutivo ON Movimento
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_r5_movimento();

-- ----------------------------------------------------------------------------
-- Salão (1,n) em Celebra: todo salão cadastrado sedia pelo menos um jogo.
-- Caminhos da violação: cadastrar um salão (Salao) e apagar ou mover para
-- outro salão um jogo (Jogo).
-- ----------------------------------------------------------------------------
CREATE FUNCTION f3_verifica_salao(p_salao INT, p_hotel INT) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    -- Salão apagado (os Jogo foram junto, em cascata): nada a exigir.
    IF NOT EXISTS (SELECT 1 FROM Salao
                   WHERE cod_salao = p_salao AND cod_hotel = p_hotel) THEN
        RETURN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM Jogo
                   WHERE cod_salao = p_salao AND cod_hotel = p_hotel) THEN
        RAISE EXCEPTION 'Salao: o salão % do hotel % não sedia nenhum jogo',
            p_salao, p_hotel;
    END IF;
END;
$$;

CREATE FUNCTION f3_salao_novo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_salao(NEW.cod_salao, NEW.cod_hotel);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_salao_novo
    AFTER INSERT ON Salao
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_salao_novo();

CREATE FUNCTION f3_salao_jogo() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM f3_verifica_salao(OLD.cod_salao, OLD.cod_hotel);
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_salao_jogo
    AFTER DELETE OR UPDATE OF cod_salao, cod_hotel ON Jogo
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION f3_salao_jogo();
