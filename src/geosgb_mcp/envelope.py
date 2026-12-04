"""Envelope das respostas: os canais 2 e 3 do contrato de proveniência.

A Sessão 1 (0.4.0) entregou só o canal 1 — `structuredContent.provenance` +
`attribution`. Desde 0.8.0 (Sessão 4) toda tool de dado devolve também:

- canal 2, `_meta` sob chaves com namespace reverse-DNS
  (`com.sidneybissoli.geosgb/provenance` e `/attribution`): o espelho fora de
  banda, para auditoria e UI, que não custa token ao modelo;
- canal 3, um SEGUNDO bloco de texto com o rodapé humano ("Fonte: … ·
  extraído em …"), para o cliente que só mostra texto.

É o mesmo envelope de `ctx.result()` do `@sbissoli/mcp-provenance` (pacote
TypeScript do mcp-br-commons, que este servidor Python não consome): bloco 1
o JSON, bloco 2 o rodapé, `_meta` com as duas chaves. O rodapé é porte fiel de
`footer.ts` com o locale pt-BR para um bloco de contrato 1.1: desde 0.10.0 o
rodapé ganha a linha de obtenção instável (`retrievalNotice`) quando
`retrieval.unstable`; as linhas de exceção da 1.3 — derivado, avisos — não se
aplicam a 1.1, como lá.

Uma diferença deliberada: lá o bloco 1 é o dado SEM a proveniência; aqui é o
objeto inteiro, igual ao `structuredContent` — tests/test_output_contract.py
prende `content[0].text == structuredContent` desde a Sessão 1 e o modelo que
só lê texto continua vendo a proveniência completa.
"""

from __future__ import annotations

import json
import re
from typing import Any

from mcp_types import CallToolResult, TextContent

META_NAMESPACE = "com.sidneybissoli.geosgb"
META_PROVENANCE = f"{META_NAMESPACE}/provenance"
META_ATTRIBUTION = f"{META_NAMESPACE}/attribution"

# Redação do locale pt-BR do mcp-provenance (decisão 5 da Fase 0 do portfólio;
# não alterar sem decisão nova lá).
REQUEST_NOTICE = "A referência completa desta informação pode ser solicitada nesta própria conversa."

# `ANOMALY_PT` do locale pt-BR do mcp-provenance: (singular, plural), na ordem do vocabulário.
ANOMALIAS_PT = {
    "timeout": ("tempo de resposta esgotado", "tempos de resposta esgotados"),
    "network": ("falha de rede", "falhas de rede"),
    "http_4xx": ("recusa da origem", "recusas da origem"),
    "http_5xx": ("erro da origem", "erros da origem"),
    "rate_limited": ("limite de consultas atingido", "limites de consultas atingidos"),
    "malformed_body": ("resposta malformada", "respostas malformadas"),
}

_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?")


def _timestamp_humano(iso: str) -> str:
    """`2026-09-17T18:04:05Z` → `17/09/2026 às 18:04 (UTC)`; data pura sem hora."""
    m = _ISO.match(iso)
    if not m:
        return iso
    y, mo, d, hh, mm = m.groups()
    return f"{d}/{mo}/{y} às {hh}:{mm} (UTC)" if hh is not None else f"{d}/{mo}/{y}"


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def aviso_de_obtencao(r: dict[str, Any]) -> str:
    """`retrievalNotice` do locale pt-BR: a frase ao leitor quando a obtenção oscilou."""
    cabeca = (
        f"Obtenção instável: {_plural(r['attempts'], 'tentativa', 'tentativas')} para "
        f"{_plural(r['requests'], 'consulta', 'consultas')} à origem"
    )
    if not r["anomalies"]:
        return f"{cabeca}."
    itens = [_plural(a["count"], *ANOMALIAS_PT[a["kind"]]) for a in r["anomalies"]]
    return f"{cabeca} ({', '.join(itens)})."


def footer(provenance: dict[str, Any]) -> str:
    """Rodapé humano de UM bloco de proveniência (contrato 1.1)."""
    partes = [f"Fonte: {provenance['source']['name']}", provenance["source_url"]]
    if provenance.get("data_vintage"):
        partes.append(f"dados de {provenance['data_vintage']}")
    partes.append(f"extraído em {_timestamp_humano(provenance['retrieved_at'])}")
    linhas = ["---", " · ".join(partes)]
    licenca = provenance["license"].get("id") or provenance["license"].get("name")
    if licenca:
        linhas.append(f"Licença: {licenca if licenca.endswith('.') else licenca + '.'}")
    retrieval = provenance.get("retrieval")
    if retrieval and retrieval["unstable"]:
        linhas.append(aviso_de_obtencao(retrieval))
    linhas.append(REQUEST_NOTICE)
    return "\n".join(linhas)


def provenance_meta(dado: dict[str, Any]) -> dict[str, Any]:
    """O espelho `_meta` (canal 2) do bloco que `dado` carrega."""
    return {META_PROVENANCE: dado["provenance"], META_ATTRIBUTION: dado["attribution"]}


def provenance_result(dado: dict[str, Any]) -> CallToolResult:
    """Resposta de tool de dado: JSON + rodapé no texto, objeto no
    `structuredContent`, espelho no `_meta`.

    `dado` é o dict que a tool montou, com `provenance` e `attribution`. O SDK
    ainda valida o `structuredContent` contra o modelo anotado em
    `Annotated[CallToolResult, Modelo]` — resposta desobediente segue virando
    `isError` (tests/test_output_contract.py).
    """
    return CallToolResult(
        content=[
            TextContent(type="text", text=json.dumps(dado, ensure_ascii=False, indent=2)),
            TextContent(type="text", text=footer(dado["provenance"])),
        ],
        structured_content=dado,
        meta=provenance_meta(dado),
    )


def deep_research_result(objeto: dict[str, Any], dado: dict[str, Any]) -> CallToolResult:
    """Resposta de `search`/`fetch` no envelope do contrato Deep Research.

    Porte de `deepResearchResult` (`@sbissoli/mcp-search`): UM bloco de texto
    com o JSON compacto do objeto do contrato — o parser do ChatGPT lê
    `content[0].text` como o objeto, e um rodapé ali seria comportamento que a
    doc não descreve —, o objeto MAIS `provenance`/`attribution` no
    `structuredContent` (as chaves do contrato vencem em colisão) e o espelho
    no `_meta`.
    """
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(objeto, ensure_ascii=False))],
        structured_content={
            "provenance": dado["provenance"],
            "attribution": dado["attribution"],
            **objeto,
        },
        meta=provenance_meta(dado),
    )
