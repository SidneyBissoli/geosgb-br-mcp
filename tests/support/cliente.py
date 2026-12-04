"""O cliente de teste (port de `cliente.ts` do `@sbissoli/mcp-tool-tests`): chama UMA tool como um
cliente MCP de verdade chamaria — `tools/list` antes do `tools/call`, pelo `Client` em memória do SDK
2.x sobre o servidor real (`geosgb_mcp.server.mcp`) — e devolve o resultado com o texto já juntado.
Comum às camadas ao vivo, de reprodução, ao gravador e aos portões de tamanho.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from mcp import Client

from geosgb_mcp import server as server_module
from geosgb_mcp.tools import occurrences as occurrences_module

# Parâmetros que levam ao resto de uma lista cortada por `limit` (os nomes deste servidor são em inglês).
PAGINADORES = ("offset",)


@dataclass(frozen=True)
class Resultado:
    is_error: bool
    estruturado: Any
    texto: str


@dataclass(frozen=True)
class LimiteDaTool:
    maximo: int
    padrao: int | None
    paginador: str | None


def _antes_de_cada_chamada() -> None:
    # O único estado em processo que guarda resposta da fonte: a lista de substâncias (24 h). Sem
    # zerar, o caso que a lê depois de outro não iria à fonte — e a gravação dele sairia vazia.
    occurrences_module._substances_cache.clear()


async def chamar_tool(nome: str, args: dict[str, Any]) -> Resultado:
    """Chama a tool e devolve o resultado, inclusive `isError` (quem chama decide se é falha)."""
    _antes_de_cada_chamada()
    async with Client(server_module.mcp) as c:
        await c.list_tools()
        r = await c.call_tool(nome, args)
    texto = "\n".join(getattr(b, "text", "") for b in r.content if getattr(b, "type", None) == "text")
    return Resultado(bool(r.is_error), r.structured_content, texto)


async def chamar_tool_ou_falhar(nome: str, args: dict[str, Any]) -> Resultado:
    """Como `chamar_tool`, mas `isError` é exceção com o texto da tool (é o que os casos esperam)."""
    r = await chamar_tool(nome, args)
    if r.is_error:
        raise AssertionError(f"{nome} respondeu isError: {r.texto[:500]}")
    return r


async def tools_anunciadas() -> list[Any]:
    async with Client(server_module.mcp) as c:
        return list((await c.list_tools()).tools)


async def nomes_das_tools() -> list[str]:
    return [t.name for t in await tools_anunciadas()]


async def limites_das_tools(nome_do_limite: str = "limit") -> dict[str, LimiteDaTool]:
    """O `limit` que cada tool anuncia (máximo e padrão do JSON Schema) e o parâmetro de página, se houver."""
    out: dict[str, LimiteDaTool] = {}
    for t in await tools_anunciadas():
        props = (t.input_schema or {}).get("properties", {})
        lim = props.get(nome_do_limite) or {}
        if not isinstance(lim.get("maximum"), int):
            continue
        paginador = next((p for p in PAGINADORES if p in props), None)
        out[t.name] = LimiteDaTool(lim["maximum"], lim.get("default"), paginador)
    return out
