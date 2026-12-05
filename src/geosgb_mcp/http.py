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

from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import __version__
from .server import mcp

MCP_PATH = "/mcp"


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "server": mcp.name, "version": __version__})


def create_app() -> Starlette:
    """O app ASGI do contêiner (também usado pelos testes, sem subir porta)."""
    return mcp.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )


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
