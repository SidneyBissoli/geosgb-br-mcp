"""Entrada Streamable HTTP: o que roda no Cloudflare Container atrás do Worker de borda
(`worker/`), que serve https://geosgb.sidneybissoli.com/mcp. Mesmo servidor do stdio
(`server.mcp`, as mesmas tools), outro transporte — o desenho do sih-br-mcp, o primeiro
servidor do portfólio em contêiner.

Rotas, na porta `PORT` (8080):

- `POST /mcp` — Streamable HTTP SEM sessão (`stateless_http`): cada pedido é independente,
  como nos irmãos em Worker ("API-style"); o contêiner pode dormir e acordar entre duas
  chamadas sem quebrar cliente nenhum. Resposta em JSON (`json_response`), sem SSE: nenhuma
  tool notifica progresso, e a mais lenta (a lista de substâncias, ~20 s a frio) cabe numa
  resposta só.
- `GET /healthz` — 200 com nome e versão; NÃO vai ao portal do SGB. É o que o Worker sonda.

O que NÃO fica aqui, de propósito: validação de Host/Origin, limite de requisições e
telemetria de uso — tudo no Worker (a exceção é a medição de obtenção de cada chamada, que
só o processo enxerga e vai ao log, `_log_de_obtencao`), o único que fala com este processo. Por isso a proteção contra
DNS rebinding do SDK é DESLIGADA de forma explícita: com o host padrão (127.0.0.1) ela só
aceitaria Host local, e o pedido encaminhado chega com `Host: geosgb.sidneybissoli.com`.
"""

from __future__ import annotations

import logging
import os

import pydantic_core
from mcp.server.transport_security import TransportSecuritySettings
from mcp_types import jsonrpc_message_adapter
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from . import __version__
from .server import mcp

MCP_PATH = "/mcp"


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "server": mcp.name, "version": __version__})


INVALID_REQUEST = -32600
HEADER_MISMATCH = -32020
META_PROTOCOL_VERSION = "io.modelcontextprotocol/protocolVersion"
_ILEGIVEL = object()  # sentinela: corpo que não é JSON (o SDK responde -32700)


class RecusaPedidoInvalido:
    """Recusa com -32600 o JSON que não é mensagem JSON-RPC válida, e com -32020 a versão contraditória.

    O SDK Python (`mcp` 2.3.0, `streamable_http.py`) devolve -32602 (Invalid params) quando o
    corpo é JSON bem formado mas o envelope não valida — `method` numérico, `jsonrpc` ausente,
    um array. A JSON-RPC 2.0 (§5.1) dá -32600 a esse caso; o `mcpscore` reprova
    (`transport_invalid_request_error_code`, medido no hospedado em 2026-12-05: 193/195). Os
    irmãos em TypeScript respondem -32600 pelo SDK deles.

    Por isso o envelope é validado AQUI, antes de o SDK ver o pedido, com o mesmo adaptador
    que ele usa (`jsonrpc_message_adapter`): o que passa segue intacto (o corpo é reentregue
    byte a byte); JSON ilegível também segue, e o SDK responde -32700, que já está certo.
    Quando o SDK passar a responder -32600, este invólucro vira redundante, não errado.

    Segunda recusa, mesma razão (medida no hospedado em 2026-12-05, depois da 0.10.1: 194/195,
    `readiness_2026_protocol_version_header_mismatch_rejected`): cabeçalho
    `MCP-Protocol-Version` que CONTRADIZ a versão que o corpo declara em
    `params._meta["io.modelcontextprotocol/protocolVersion"]` é HeaderMismatch (-32020,
    HTTP 400). O SDK faz essa conferência (`mcp.shared.inbound`), mas só no caminho da era
    2026-07-28, e escolhe a era pelo CABEÇALHO: com o cabeçalho legado o pedido moderno cai no
    caminho antigo e volta -32601 com 200. Cliente que diz duas versões ao mesmo tempo recebe a
    recusa, não uma das duas respostas. Pedido sem `_meta` de versão (o legado) não é tocado.
    """

    def __init__(self, app: ASGIApp, path: str) -> None:
        self.app = app
        self.path = path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"].rstrip("/") != self.path:
            await self.app(scope, receive, send)
            return

        partes: list[bytes] = []
        while True:
            msg = await receive()
            if msg["type"] != "http.request":  # desconexão antes do corpo inteiro
                await self.app(scope, receive, send)
                return
            partes.append(msg.get("body", b""))
            if not msg.get("more_body", False):
                break
        corpo = b"".join(partes)

        try:
            bruto = pydantic_core.from_json(corpo)
        except ValueError:
            bruto = _ILEGIVEL
        if bruto is not _ILEGIVEL:
            try:
                jsonrpc_message_adapter.validate_python(bruto, by_name=False)
            except ValidationError:
                resposta = JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {
                            "code": INVALID_REQUEST,
                            "message": "Invalid Request: the body is not a valid JSON-RPC 2.0 message",
                        },
                    },
                    status_code=400,
                )
                await resposta(scope, receive, send)
                return

            cabecalho = _cabecalho(scope, b"mcp-protocol-version")
            declarada = _versao_do_corpo(bruto)
            if cabecalho is not None and declarada is not None and cabecalho != declarada:
                resposta = JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": bruto.get("id"),
                        "error": {
                            "code": HEADER_MISMATCH,
                            "message": (
                                f"MCP-Protocol-Version header ({cabecalho}) does not match "
                                f"params._meta protocol version ({declarada})"
                            ),
                        },
                    },
                    status_code=400,
                )
                await resposta(scope, receive, send)
                return

        entregue = False

        async def reentrega() -> Message:
            nonlocal entregue
            if not entregue:
                entregue = True
                return {"type": "http.request", "body": corpo, "more_body": False}
            return await receive()

        await self.app(scope, reentrega, send)


def _cabecalho(scope: Scope, nome: bytes) -> str | None:
    for chave, valor in scope.get("headers", []):
        if chave.lower() == nome:
            return valor.decode("latin-1").strip()
    return None


def _versao_do_corpo(bruto: object) -> str | None:
    """A versão que o pedido declara no envelope por pedido da era 2026-07-28, ou None."""
    if not isinstance(bruto, dict):
        return None
    params = bruto.get("params")
    meta = params.get("_meta") if isinstance(params, dict) else None
    versao = meta.get(META_PROTOCOL_VERSION) if isinstance(meta, dict) else None
    return versao if isinstance(versao, str) else None


def app_do_sdk() -> ASGIApp:
    """O app do SDK SEM o invólucro: o que o SDK faz sozinho. Só os testes o usam direto — o
    sentinela (tests/test_sdk_sentinela.py) prende os dois defeitos que `RecusaPedidoInvalido`
    contorna e reprova quando o SDK os consertar, para o remendo sair."""
    return mcp.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )


def create_app() -> ASGIApp:
    """O app ASGI do contêiner (também usado pelos testes, sem subir porta)."""
    return RecusaPedidoInvalido(app_do_sdk(), MCP_PATH)


def _log_de_obtencao() -> None:
    """A medição de obtenção de cada chamada (`geosgb_mcp.obtencao`) vai ao stderr do
    contêiner, que a Cloudflare guarda nos logs do Worker. Só aqui: no stdio, o log
    fica no nível padrão (WARNING) e não polui o cliente local."""
    log = logging.getLogger("geosgb_mcp.obtencao")
    if not log.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(h)
    log.setLevel(logging.INFO)
    log.propagate = False


def main() -> None:
    import uvicorn

    _log_de_obtencao()
    uvicorn.run(
        create_app(),
        host=os.environ.get("GEOSGB_HTTP_HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8080")),
        log_level=os.environ.get("GEOSGB_LOG_LEVEL", "info"),
        # O Worker é o proxy; o IP do cliente real vem no cabeçalho dele, não importa aqui.
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
