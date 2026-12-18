"""Novas tentativas ao baixar do Confaz (a rotina diária parou em 18/12/2026 por um tempo esgotado)."""
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import conv142 as c  # noqa: E402

URL = "https://www.confaz.fazenda.gov.br/x"


def _resposta(status: int) -> httpx.Response:
    return httpx.Response(status, content=b"ok", request=httpx.Request("GET", URL))


@pytest.fixture
def sem_espera(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)


def _get_em_sequencia(monkeypatch, respostas):
    chamadas = []

    def falso(url, **kw):
        chamadas.append(url)
        r = respostas[len(chamadas) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(httpx, "get", falso)
    return chamadas


def test_tempo_esgotado_e_depois_responde(monkeypatch, sem_espera):
    chamadas = _get_em_sequencia(monkeypatch, [httpx.ReadTimeout("lento"), _resposta(503), _resposta(200)])
    assert c.baixar_com_tentativas(URL, timeout=1) == b"ok"
    assert len(chamadas) == 3


def test_desiste_depois_das_tentativas(monkeypatch, sem_espera):
    chamadas = _get_em_sequencia(monkeypatch, [httpx.ReadTimeout("lento")] * 4)
    with pytest.raises(httpx.ReadTimeout):
        c.baixar_com_tentativas(URL, timeout=1)
    assert len(chamadas) == 4


def test_pagina_inexistente_nao_repete(monkeypatch, sem_espera):
    chamadas = _get_em_sequencia(monkeypatch, [_resposta(404)])
    with pytest.raises(httpx.HTTPStatusError):
        c.baixar_com_tentativas(URL, timeout=1)
    assert len(chamadas) == 1
