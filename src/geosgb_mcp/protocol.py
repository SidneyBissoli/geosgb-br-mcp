"""Identidade do servidor e as três recusas/anúncios que o SDK não faz.

Fecha os achados do `mcpscore` medidos contra o stdio em 2026-12-03 (0.7.0,
SDK 2.3.0: 122/143, um bloqueante HIGH). Os irmãos TypeScript fecharam os
mesmos em 30/08/2026 (src/pagination.ts e src/discover.ts de cada um); aqui é
o porte para o SDK Python, pela via que ele oferece: middleware de contexto
(`ServerMiddleware`), que roda antes da validação de params e do handler.

1. Identidade (`serverInfo`): `version` (era vazio — o SDK nunca põe o dele),
   `title`, `websiteUrl` e `icons`.
2. Cursor de paginação desconhecido → `-32602`. Nenhuma lista deste servidor
   tem segunda página, então nenhum cursor foi emitido por ele; os handlers do
   SDK ignoram `params.cursor` e devolvem a lista inteira. A spec
   (§Pagination, Error Handling) manda recusar com Invalid params. Se um dia
   uma lista paginar de verdade, esta regra deixa de valer
   (tests/test_surface.py prende a premissa: nenhuma lista traz `nextCursor`).
3. `server/discover` anuncia TODAS as revisões que o servidor atende. O
   handler do SDK lista só as modernas (2026-07-28) por desenho, e o cliente
   legado que perguntasse leria que 2025-11-25 não é atendida — e é.
4. `listChanged` declarado nas três listas, como os irmãos (o SDK TypeScript
   declara por padrão). O catálogo é estático: a promessa de notificar quando
   ele mudar nunca é exercida, e nunca é quebrada.
"""

from __future__ import annotations

import base64
import functools
from importlib.resources import files
from typing import Any

from mcp.server.context import CallNext, ServerRequestContext
from mcp.server.lowlevel.server import NotificationOptions
from mcp.server.mcpserver import MCPServer
from mcp.shared.exceptions import MCPError
from mcp_types import DiscoverResult, Icon
from mcp_types.version import SUPPORTED_PROTOCOL_VERSIONS

from . import __version__

TITLE = "GeoSGB — Serviço Geológico do Brasil"
# Sem site próprio ainda (roadmap, Sessão 4): o endereço do projeto é o repositório.
WEBSITE_URL = "https://github.com/SidneyBissoli/geosgb-br-mcp"

INVALID_PARAMS = -32602

# Os métodos de lista paginável que ESTE servidor serve. `prompts/list` entra:
# o MCPServer declara a capacidade `prompts` (com zero prompts), e para método
# servido a resposta certa a um cursor inventado é -32602, não -32601.
PAGINATED_LIST_METHODS = (
    "tools/list",
    "resources/list",
    "resources/templates/list",
    "prompts/list",
)


def icon_bytes() -> bytes:
    """O PNG 512×512 do pacote (gerado por scripts/gerar_icone.py)."""
    return files("geosgb_mcp").joinpath("data/icon.png").read_bytes()


def server_icons() -> list[Icon]:
    data_uri = "data:image/png;base64," + base64.b64encode(icon_bytes()).decode("ascii")
    return [Icon(src=data_uri, mime_type="image/png", sizes=["512x512"])]


def identity() -> dict[str, Any]:
    """Os argumentos de identidade do construtor do `MCPServer`."""
    return {
        "title": TITLE,
        "version": __version__,
        "website_url": WEBSITE_URL,
        "icons": server_icons(),
    }


async def refuse_unknown_cursor(ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> Any:
    """Recusa com -32602 a lista pedida com `cursor` (ver o cabeçalho, item 2)."""
    params = ctx.params if isinstance(ctx.params, dict) else None
    if (
        ctx.request_id is not None
        and ctx.method in PAGINATED_LIST_METHODS
        and params is not None
        and params.get("cursor") is not None
    ):
        raise MCPError(
            INVALID_PARAMS,
            f"Invalid params: unknown pagination cursor for {ctx.method}. "
            "This server never issues cursors: every list fits in one page.",
        )
    return await call_next(ctx)


async def announce_all_versions(ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> Any:
    """`server/discover` com as revisões legadas também (ver o cabeçalho, item 3).

    Lê `SUPPORTED_PROTOCOL_VERSIONS` do SDK na hora — a lista acompanha o SDK
    instalado, sem número escrito aqui. Mais nova primeiro."""
    result = await call_next(ctx)
    if ctx.method != "server/discover":
        return result
    todas = sorted(set(SUPPORTED_PROTOCOL_VERSIONS), reverse=True)
    if isinstance(result, DiscoverResult):
        return result.model_copy(update={"supported_versions": todas})
    if isinstance(result, dict) and "supportedVersions" in result:
        return {**result, "supportedVersions": todas}
    return result


def install(server: MCPServer) -> None:
    """Liga os itens 2–4 do cabeçalho num `MCPServer` já construído."""
    server.middleware.extend([refuse_unknown_cursor, announce_all_versions])
    # Item 4: `run()` chama `create_initialization_options()` sem argumentos;
    # aqui ele passa a levar as três listas como `listChanged`. API privada
    # (`_lowlevel_server`), como `_tool_manager` em server.py — o teto `<3`
    # do pyproject e tests/test_surface.py vigiam.
    lowlevel = server._lowlevel_server
    original = lowlevel.create_initialization_options
    lowlevel.create_initialization_options = functools.partial(  # type: ignore[method-assign]
        original,
        NotificationOptions(prompts_changed=True, resources_changed=True, tools_changed=True),
    )
