"""Diagnóstico de origem no SUCESSO (contrato de proveniência 1.1, desde 0.10.0).

O cliente é o ponto único de rede do servidor: toda tentativa e toda anomalia superada passam pelo
coletor de `GeoSGBClient`, e `retrieval()` devolve o bloco na forma canônica do `@sbissoli/mcp-provenance`
(chaves em ordem fixa, anomalias somadas por classe na ordem do vocabulário, `unstable` derivado).
Sem rede: cada caso é uma fila de respostas num `httpx.MockTransport`.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from geosgb_mcp import client as client_module
from geosgb_mcp.client import ANOMALY_KINDS, GeoSGBClient, SourceError
from geosgb_mcp.envelope import aviso_de_obtencao

OK = {"features": [{"attributes": {"ID_OCORRENCIA": 1}}]}


def _cliente(monkeypatch, fila: list[httpx.Response | Exception]) -> tuple[GeoSGBClient, list[httpx.Request]]:
    pedidos: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        pedidos.append(request)
        item = fila.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    real = httpx.AsyncClient

    class Falso(real):
        def __init__(self, **kw: Any) -> None:
            super().__init__(transport=httpx.MockTransport(handler), **kw)

    monkeypatch.setattr(client_module.httpx, "AsyncClient", Falso)
    return GeoSGBClient(retry_delay=0.0), pedidos


def _html() -> httpx.Response:
    return httpx.Response(200, text="<!DOCTYPE html><title>Manutenção</title>", headers={"content-type": "text/html"})


def _envelope(codigo: int) -> httpx.Response:
    # A forma medida em 2026-12-04: HTTP 200, corpo com `error.code`.
    return httpx.Response(200, json={"error": {"code": codigo, "message": "Failed to execute query.", "details": []}})


def test_vocabulario_e_o_do_contrato():
    """A ordem do enum é a ordem de serialização de `anomalies` no TS: igual lá e aqui."""
    assert ANOMALY_KINDS == ("timeout", "network", "http_4xx", "http_5xx", "rate_limited", "malformed_body")


async def test_sem_ida_nao_mede():
    c = GeoSGBClient()
    assert c.retrieval() is None


@pytest.mark.parametrize(
    "anomalia, classe",
    [
        (httpx.Response(503), "http_5xx"),
        (httpx.Response(429), "rate_limited"),
        (_envelope(500), "http_5xx"),
        (_envelope(429), "rate_limited"),
        (_html(), "malformed_body"),
        (httpx.Response(200, text='{"features": ['), "malformed_body"),
        (httpx.Response(200, json=[1, 2]), "malformed_body"),
        (httpx.ReadTimeout("lento"), "timeout"),
        (httpx.ConnectError("recusado"), "network"),
        (httpx.RemoteProtocolError("cortado"), "network"),
    ],
    ids=["503", "429", "envelope-500", "envelope-429", "html-200", "json-truncado", "json-lista",
         "timeout", "conexao", "protocolo"],
)
async def test_anomalia_superada_conta_e_sai_instavel(monkeypatch, anomalia, classe):
    c, pedidos = _cliente(monkeypatch, [anomalia, httpx.Response(200, json=OK)])
    try:
        assert await c.query("ocorrencias") == OK
    finally:
        await c.close()
    assert len(pedidos) == 2
    assert c.retrieval() == {
        "requests": 1,
        "attempts": 2,
        "anomalies": [{"kind": classe, "count": 1}],
        "unstable": True,
    }


async def test_idas_somam_e_anomalias_saem_na_ordem_do_vocabulario(monkeypatch):
    """Duas idas no mesmo cliente (a chamada), anomalias coletadas fora de ordem:
    a soma é por classe e a ordem é a do vocabulário, não a da coleta."""
    fila: list[httpx.Response | Exception] = [
        _html(), httpx.Response(503), httpx.Response(200, json=OK),
        httpx.Response(503), httpx.Response(200, json=OK),
    ]
    c, _ = _cliente(monkeypatch, fila)
    try:
        await c.query("ocorrencias")
        await c.query("afloramentos")
    finally:
        await c.close()
    assert c.retrieval() == {
        "requests": 2,
        "attempts": 5,
        "anomalies": [{"kind": "http_5xx", "count": 2}, {"kind": "malformed_body", "count": 1}],
        "unstable": True,
    }


@pytest.mark.parametrize("resposta", [httpx.Response(400), _envelope(400)], ids=["http-400", "envelope-400"])
async def test_recusa_do_pedido_nao_se_repete(monkeypatch, resposta):
    """4xx é do pedido, não da origem oscilando: uma tentativa só, e erro — nunca
    "0 resultados" (até 0.9.1 o envelope 400 passava como sucesso)."""
    c, pedidos = _cliente(monkeypatch, [resposta])
    with pytest.raises((httpx.HTTPStatusError, SourceError)):
        await c.query("ocorrencias")
    await c.close()
    assert len(pedidos) == 1
    assert c.retrieval()["anomalies"] == [{"kind": "http_4xx", "count": 1}]


async def test_corpo_fora_da_forma_em_todas_as_tentativas_e_erro(monkeypatch):
    c, pedidos = _cliente(monkeypatch, [_html(), _html(), _html()])
    with pytest.raises(SourceError, match="fora da forma"):
        await c.query("ocorrencias")
    await c.close()
    assert len(pedidos) == 3
    assert c.retrieval() == {
        "requests": 1, "attempts": 3, "anomalies": [{"kind": "malformed_body", "count": 3}], "unstable": True,
    }


def test_aviso_ao_leitor_e_o_do_locale_pt_br():
    """Porte de `ptBR.retrievalNotice` (mcp-provenance/src/locale.ts): plural por
    contagem, anomalias separadas por vírgula."""
    assert aviso_de_obtencao({"requests": 1, "attempts": 2, "anomalies": [], "unstable": True}) == (
        "Obtenção instável: 2 tentativas para 1 consulta à origem."
    )
    assert aviso_de_obtencao({
        "requests": 2,
        "attempts": 4,
        "anomalies": [{"kind": "timeout", "count": 1}, {"kind": "http_5xx", "count": 2}],
        "unstable": True,
    }) == (
        "Obtenção instável: 4 tentativas para 2 consultas à origem "
        "(1 tempo de resposta esgotado, 2 erros da origem)."
    )
