"""SENTINELA DO SDK (05/12/2026): avisa quando o SDK Python consertou o que `RecusaPedidoInvalido`
contorna, para o remendo sair.

O invólucro (`geosgb_mcp.http`) corrige um desvio do SDK `mcp`, medido na 2.3.0 e de novo na
2.4.1: cabeçalho `MCP-Protocol-Version` que contradiz a versão do `params._meta` passa — o SDK
escolhe a era pelo cabeçalho e não confere o corpo; a spec 2026-07-28 manda HeaderMismatch
(-32020).

O invólucro continua correto depois do conserto — só fica redundante —, e por isso ninguém o
tiraria. Este teste roda o app do SDK SEM ele e prende o defeito: quando falhar, o SDK
consertou; a mensagem diz o que remover. O `pyproject.toml` aceita `mcp>=2.4,<3` sem pino e o
CI resolve a versão mais nova a cada execução (e semanalmente, pelo agendamento do `ci.yml`),
então o conserto chega aqui sem ninguém olhar o changelog do SDK.

Já cumpriu o papel uma vez: o primeiro desvio (-32602 no lugar de -32600 para envelope JSON-RPC
inválido) foi consertado no SDK 2.4.0, o sentinela reprovou no CI agendado de 21/12/2026 e a
validação do envelope saiu do invólucro em 29/12/2026. O -32600 segue preso como promessa do
servidor em tests/test_http.py (`test_envelope_invalido_e_32600`).
"""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from geosgb_mcp.http import MCP_PATH, app_do_sdk

CABECALHOS = {
    "accept": "application/json, text/event-stream",
    "content-type": "application/json",
    "mcp-protocol-version": "2025-06-18",
    "host": "geosgb.sidneybissoli.com",
}
REMOVER = "o SDK `mcp` consertou: remova de `RecusaPedidoInvalido` (src/geosgb_mcp/http.py) "


@pytest.fixture(scope="module")
def sdk_cru():
    with TestClient(app_do_sdk(), base_url="https://geosgb.sidneybissoli.com") as c:
        yield c


def test_sdk_ainda_nao_confere_cabecalho_contra_o_corpo(sdk_cru):
    cab = {**CABECALHOS, "mcp-protocol-version": "2025-11-25", "mcp-method": "server/discover"}
    meta = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "teste", "version": "0"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    r = sdk_cru.post(MCP_PATH, json={"jsonrpc": "2.0", "id": 23, "method": "server/discover",
                                     "params": {"_meta": meta}}, headers=cab)
    codigo = r.json().get("error", {}).get("code")
    assert codigo != -32020, REMOVER + "a conferência cabeçalho × `_meta` (-32020) e os testes dela"
