"""Camada 4a: a escolha de tool com modelo real. A API da Anthropic COBRA — só roda com pedido do dono.

Port do `runEval` do `@sbissoli/mcp-evals`: para cada consulta de `queries.py`, uma chamada à Messages
API com o catálogo REAL (`tools/list` do servidor) e `tool_choice: any`; conta acerto quando a tool
escolhida está entre as esperadas. Sem `ANTHROPIC_API_KEY`, sai 0 sem chamar nada (como os irmãos).

    python -m evals.run_selection          # EVAL_MODEL, EVAL_CONCURRENCY opcionais

Saída 2 quando a acurácia top-1 das consultas avaliadas fica abaixo de 80% ou alguma não foi avaliada.
"""

from __future__ import annotations

import asyncio
import os
import sys

import httpx
from mcp import Client

from geosgb_mcp import server as server_module

from .queries import FIXTURES, EvalFixture

MODELO_PADRAO = "claude-opus-4-8"
PORTAO_TOP1 = 0.80
SISTEMA = (
    "Você é um assistente com acesso a ferramentas sobre os dados geológicos públicos do Serviço "
    "Geológico do Brasil (GeoSGB). Escolha a ferramenta que responde à pergunta do usuário."
)


async def catalogo() -> list[dict]:
    async with Client(server_module.mcp) as c:
        tools = (await c.list_tools()).tools
    return [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema} for t in tools]


async def prever(http: httpx.AsyncClient, f: EvalFixture, tools: list[dict], modelo: str, chave: str) -> str | None:
    corpo = {
        "model": modelo,
        "max_tokens": 1024,
        "system": SISTEMA,
        "tools": tools,
        "tool_choice": {"type": "any"},
        "messages": [{"role": "user", "content": f.query}],
    }
    cab = {"x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for tentativa in range(4):
        r = await http.post("https://api.anthropic.com/v1/messages", json=corpo, headers=cab)
        if r.status_code in (429, 500, 502, 503, 529) and tentativa < 3:
            await asyncio.sleep(2 * (tentativa + 1))
            continue
        r.raise_for_status()
        return next((b["name"] for b in r.json().get("content", []) if b.get("type") == "tool_use"), None)
    return None


async def rodar() -> int:
    chave = os.environ.get("ANTHROPIC_API_KEY")
    if not chave:
        print("ANTHROPIC_API_KEY não está definido — pulando a execução com modelo real (a 4a cobra).")
        return 0
    modelo = os.environ.get("EVAL_MODEL") or MODELO_PADRAO
    sem = asyncio.Semaphore(int(os.environ.get("EVAL_CONCURRENCY") or 4))
    tools = await catalogo()
    print(f"Rodando {len(FIXTURES)} consultas contra {len(tools)} tools (modelo {modelo})…")

    async with httpx.AsyncClient(timeout=120) as http:

        async def um(f: EvalFixture) -> tuple[EvalFixture, str | None, str]:
            async with sem:
                try:
                    return f, await prever(http, f, tools, modelo, chave), ""
                except httpx.HTTPError as exc:
                    return f, None, str(exc)[:200]

        rs = await asyncio.gather(*(um(f) for f in FIXTURES))

    avaliadas = [(f, p) for f, p, e in rs if not e]
    erros = [(f, e) for f, _, e in rs if e]
    certas = sum(p in f.expected_tools for f, p in avaliadas)
    top1 = certas / len(avaliadas) if avaliadas else 0.0
    print(f"Acurácia top-1: {top1:.1%} ({certas}/{len(avaliadas)} avaliadas)")
    for f, p in avaliadas:
        if p not in f.expected_tools:
            print(f"  {f.id}: escolheu {p}, esperado {' ou '.join(f.expected_tools)} — {f.query}")
    for f, e in erros:
        print(f"  {f.id}: NÃO avaliada — {e}", file=sys.stderr)
    return 0 if top1 >= PORTAO_TOP1 and not erros else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(rodar()))
