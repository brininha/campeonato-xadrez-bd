"""Funções auxiliares dos testes de restrição."""

import psycopg
import pytest

from comum import db


def rodar(comando: str) -> None:
    """Roda o SQL numa transação e faz COMMIT (os triggers adiados valem)."""
    with db.conectar() as conn:
        conn.execute(comando)


def espera_erro(comando: str, codigo: str) -> str:
    """O comando precisa ser recusado por um trigger com 'codigo: ...'.

    Ex.: espera_erro("UPDATE ...", "R2"). Devolve a mensagem do banco.
    """
    with pytest.raises(psycopg.errors.RaiseException) as erro:
        rodar(comando)
    mensagem = erro.value.diag.message_primary
    assert mensagem.startswith(f"{codigo}:"), mensagem
    return mensagem


def um_valor(consulta: str):
    """Primeiro valor da primeira linha do SELECT."""
    linha = db.consultar(consulta)[0]
    return next(iter(linha.values()))


def novo_jogo(num=99, salao=1, hotel=1, jornada=4, arbitro=201,
              brancas=102, pretas=103, entradas=100) -> str:
    """SQL de um jogo completo: Jogo + 2 Joga + 1 Movimento.

    Os valores padrão formam um jogo válido no seed: Salão Rei do Xadrez Real
    em 17/11, árbitra dos EUA, Brasil x Rússia.
    """
    return f"""
        INSERT INTO Jogo (num_consecutivo, qtd_entradas_vendidas, cod_salao,
                          cod_hotel, cod_jornada, num_arbitro)
        VALUES ({num}, {entradas}, {salao}, {hotel}, {jornada}, {arbitro});
        INSERT INTO Joga VALUES ({num}, {brancas}, 'Brancas'), ({num}, {pretas}, 'Pretas');
        INSERT INTO Movimento VALUES ({num}, 1, 'e4', NULL);
    """