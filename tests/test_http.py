"""A entrada Streamable HTTP do contêiner (`geosgb_mcp.http`), offline: o app ASGI de verdade
pelo `TestClient` do Starlette (que roda o lifespan, de que o modo sem sessão precisa), sem
porta e sem rede — as chamadas de tool usam só `search`/`fetch` locais.

O que se prende: `/healthz` leve e com a versão; o `/mcp` sem sessão responde em JSON a
pedidos independentes (sem `Mcp-Session-Id`), lista as mesmas 8 tools do stdio e aceita o
Host do domínio público, que é como o Worker encaminha.
"""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from geosgb_mcp import __version__
from geosgb_mcp.http import MCP_PATH, create_app

CABECALHOS = {
    "accept": "application/json, text/event-stream",
    "content-type": "application/json",
    "mcp-protocol-version": "2025-06-18",
    "host": "geosgb.sidneybissoli.com",
}


@pytest.fixture(scope="module")
def cliente():
    with TestClient(create_app(), base_url="https://geosgb.sidneybissoli.com") as c:
        yield c


def _rpc(cliente: TestClient, metodo: str, params: dict | None = None, id_: int = 1) -> dict:
    corpo = {"jsonrpc": "2.0", "id": id_, "method": metodo, "params": params or {}}
    r = cliente.post(MCP_PATH, json=corpo, headers=CABECALHOS)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/json")
    assert "mcp-session-id" not in r.headers, "sem sessão: cada pedido é independente"
    return r.json()


def test_healthz_diz_nome_e_versao(cliente):
    r = cliente.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "server": "geosgb", "version": __version__}


def test_initialize_com_host_publico(cliente):
    init = _rpc(cliente, "initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "teste", "version": "0"}})
    info = init["result"]["serverInfo"]
    assert (info["name"], info["version"]) == ("geosgb", __version__)


def test_tools_list_sem_initialize_previo(cliente):
    # Sem sessão, um pedido não depende do anterior: é assim que o contêiner pode dormir entre eles.
    tools = _rpc(cliente, "tools/list", id_=2)["result"]["tools"]
    assert len(tools) == 8 and "search_mineral_occurrences" in {t["name"] for t in tools}


def test_tools_call_local(cliente):
    r = _rpc(cliente, "tools/call", {"name": "fetch", "arguments": {"id": "subst:Lítio"}}, id_=3)["result"]
    assert r.get("isError") is not True
    assert r["structuredContent"]["title"] == "Lítio — substância mineral (75 ocorrências)"


def test_era_2026_07_28_sem_initialize(cliente):
    # A era nova do protocolo: sem initialize, cada pedido leva o envelope em `_meta` e o
    # cabeçalho `mcp-method`. O sih levava 400 aqui até 25/09/2026 e o mcpscore reprovava.
    meta = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "teste", "version": "0"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    for i, metodo in enumerate(("server/discover", "tools/list"), 10):
        cab = {**CABECALHOS, "mcp-protocol-version": "2026-07-28", "mcp-method": metodo}
        r = cliente.post(MCP_PATH, json={"jsonrpc": "2.0", "id": i, "method": metodo, "params": {"_meta": meta}}, headers=cab)
        assert r.status_code == 200, r.text
    assert len(r.json()["result"]["tools"]) == 8


@pytest.mark.parametrize(
    "corpo",
    [
        {"jsonrpc": "2.0", "id": 24, "method": 123},  # a sonda do mcpscore: method numérico
        {"id": 24, "method": "ping"},  # sem `jsonrpc`
        [{"jsonrpc": "2.0", "id": 24, "method": "ping"}],  # array (lote, fora do MCP)
    ],
)
def test_envelope_invalido_e_32600(cliente, corpo):
    # JSON-RPC 2.0 §5.1: JSON legível que não é mensagem válida é Invalid Request (-32600). O SDK
    # Python 2.3.0 responde -32602; `RecusaPedidoInvalido` corrige antes de o pedido chegar nele.
    r = cliente.post(MCP_PATH, json=corpo, headers=CABECALHOS)
    assert r.status_code == 400
    assert r.json() == {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32600, "message": "Invalid Request: the body is not a valid JSON-RPC 2.0 message"},
    }


def test_json_ilegivel_segue_ao_sdk_com_32700(cliente):
    r = cliente.post(MCP_PATH, content=b'{"jsonrpc": "2.0", "id": 1,', headers=CABECALHOS)
    assert r.status_code == 400 and r.json()["error"]["code"] == -32700


def test_pedido_valido_atravessa_o_involucro_intacto(cliente):
    # O corpo lido pela validação é reentregue ao SDK byte a byte.
    assert _rpc(cliente, "ping", id_=25) == {"jsonrpc": "2.0", "id": 25, "result": {}}


_META_MODERNO = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "teste", "version": "0"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


def test_cabecalho_contradiz_versao_do_corpo_e_32020(cliente):
    # A sonda do mcpscore: cabeçalho legado, corpo moderno. O SDK escolhe a era pelo cabeçalho e
    # respondia -32601 com 200; a spec manda HeaderMismatch (-32020) com 400.
    cab = {**CABECALHOS, "mcp-protocol-version": "2025-11-25", "mcp-method": "server/discover"}
    corpo = {"jsonrpc": "2.0", "id": 23, "method": "server/discover", "params": {"_meta": _META_MODERNO}}
    r = cliente.post(MCP_PATH, json=corpo, headers=cab)
    assert r.status_code == 400
    erro = r.json()
    assert erro["id"] == 23 and erro["error"]["code"] == -32020
    assert "2025-11-25" in erro["error"]["message"] and "2026-07-28" in erro["error"]["message"]


def test_cabecalho_igual_ao_corpo_e_legado_sem_meta_seguem(cliente):
    cab = {**CABECALHOS, "mcp-protocol-version": "2026-07-28", "mcp-method": "server/discover"}
    corpo = {"jsonrpc": "2.0", "id": 26, "method": "server/discover", "params": {"_meta": _META_MODERNO}}
    assert cliente.post(MCP_PATH, json=corpo, headers=cab).status_code == 200
    # Legado: cabeçalho de versão e corpo sem `_meta` de versão — nada a contradizer.
    assert _rpc(cliente, "tools/list", id_=27)["result"]["tools"]
