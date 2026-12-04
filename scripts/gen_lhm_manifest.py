"""Gera `lhm.plugin.json`, o manifesto que o LobeHub ingere (`npx -y @lobehub/market-cli plugin
update --dir .`). O diretório não relê o repositório nem o PyPI: a ficha só muda quando este
manifesto é publicado. As ferramentas vêm do `tools/list` real do servidor; identidade e versão,
do server.json e do pacote. `tests/test_lhm_manifest.py` reprova o manifesto defasado.

As descrições passam por `inspect.cleandoc`: são docstrings, e o Python 3.13 tira a indentação
delas no compilador enquanto o 3.10 e o 3.12 não tiram. Sem isto, o manifesto gerado no laptop
(3.13) reprovava no CI (3.10/3.12).

Uso: python scripts/gen_lhm_manifest.py
"""

from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path

from geosgb_mcp import __version__
from geosgb_mcp.server import mcp

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "lhm.plugin.json"


async def manifesto() -> dict:
    sj = json.loads((RAIZ / "server.json").read_text(encoding="utf-8"))
    tools = [
        {"name": t.name, "title": t.title, "description": inspect.cleandoc(t.description or ""), "inputSchema": t.input_schema}
        for t in await mcp.list_tools()
    ]
    return {
        "identifier": "sidneybissoli-geosgb-br-mcp",
        "name": sj["title"],
        "version": __version__,
        "icon": "⛏️",
        "description": (
            "Servidor MCP dos dados geológicos do Brasil a partir do GeoSGB, o geoportal do Serviço "
            "Geológico do Brasil (SGB/CPRM): ocorrências minerais, terras raras, afloramentos e "
            "unidades litoestratigráficas. Brazil's geological data for your AI assistant: mineral "
            "occurrences, rare earths, outcrops and lithostratigraphic units from the Geological "
            "Survey of Brazil, with the source on every answer. Hosted on Cloudflare (Streamable "
            "HTTP, no auth) or local stdio via PyPI (uvx geosgb-mcp)."
        ),
        "author": "Sidney da Silva Pereira Bissoli",
        "authorUrl": "https://github.com/SidneyBissoli",
        "homepage": sj["repository"]["url"],
        "cloudEndpoint": sj["remotes"][0]["url"],
        "category": "science-education",
        "tags": [
            "geology",
            "geologia",
            "brazil",
            "brasil",
            "mineral-occurrences",
            "rare-earth-elements",
            "mining",
            "cprm",
            "sgb",
            "geosgb",
            "open-data",
            "provenance",
        ],
        "tools": tools,
        "resources": [],
        "prompts": [],
    }


def main() -> None:
    dados = asyncio.run(manifesto())
    SAIDA.write_bytes((json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(f"{SAIDA.name}: {len(dados['tools'])} tools, versão {dados['version']}")


if __name__ == "__main__":
    main()
