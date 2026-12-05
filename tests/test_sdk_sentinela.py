"""SENTINELA DO SDK (05/12/2026): avisa quando o SDK Python consertou o que `RecusaPedidoInvalido`
contorna, para o remendo sair.

O invólucro (`geosgb_mcp.http`) corrige dois desvios do SDK `mcp` medidos na 2.3.0:

1. JSON legível que não é mensagem JSON-RPC válida (method numérico, sem `jsonrpc`, array) recebe
   -32602 (Invalid params); o JSON-RPC 2.0 §5.1 manda -32600 (Invalid Request).
2. Cabeçalho `MCP-Protocol-Version` que contradiz a versão do `params._meta` passa: o SDK escolhe
   a era pelo cabeçalho e não confere o corpo; a spec 2026-07-28 manda HeaderMismatch (-32020).

O invólucro continua correto depois do conserto — só fica redundante —, e por isso ninguém o
tiraria. Estes testes rodam o app do SDK SEM ele e prendem o defeito: quando um falhar, o SDK
consertou aquela parte; a mensagem diz o que remover. O `pyproject.toml` aceita `mcp>=2,<3` sem
pino e o CI resolve a versão mais nova a cada execução (e semanalmente, pelo agendamento do
`ci.yml`), então o conserto chega aqui sem ninguém olhar o changelog do SDK.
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


@pytest.mark.parametrize(
    "corpo",
    [
        {"jsonrpc": "2.0", "id": 24, "method": 123},
        {"id": 24, "method": "ping"},
        [{"jsonrpc": "2.0", "id": 24, "method": "ping"}],
    ],
)
def test_sdk_ainda_responde_32602_a_envelope_invalido(sdk_cru, corpo):
    codigo = sdk_cru.post(MCP_PATH, json=corpo, headers=CABECALHOS).json().get("error", {}).get("code")
    assert codigo != -32600, REMOVER + "a validação do envelope (-32600) e os testes dela em test_http.py"
    # Outro código que não o -32602 de antes: o SDK mudou; reveja se o invólucro ainda é necessário.
    assert codigo == -32602, f"o SDK passou a responder {codigo}: reveja a validação do envelope do invólucro"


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
