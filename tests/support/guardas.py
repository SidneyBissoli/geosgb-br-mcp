"""Camada 1 e portões (port de `cobertura.ts` e `tamanho.ts` do `@sbissoli/mcp-tool-tests`), em funções
puras: cada teste é só `assert problemas(...) == []`.

Tudo deriva do que o servidor ANUNCIA em `tools/list`, nunca de lista mantida à mão: tool nova reprova
até ter caso, gravação, consulta de escolha de tool, pergunta de resposta e caso amplo; e o caminho
inverso também — o que cita tool que não existe mais é erro, para as tabelas não apodrecerem caladas.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .cliente import LimiteDaTool
from .gravacao import ler_gravacao

# O que uma resposta de tool pode ter, em caracteres, para chegar inteira ao cliente (o Claude Code
# corta a saída de MCP em ~25 mil tokens). O mesmo número dos irmãos.
LIMITE_RESPOSTA_CARACTERES = 80_000


@dataclass(frozen=True)
class TabelaDeCobertura:
    """Uma tabela que tem de cobrir TODA tool anunciada (casos, consultas 4a, perguntas 4b, amplos)."""

    onde: str
    cobre: Sequence[str]
    # Toda tool que a tabela CITA, para a checagem inversa. Padrão: `cobre` (na 4b, tool + also_ok).
    cita: Sequence[str] | None = None
    ids: Sequence[str] | None = None


@dataclass(frozen=True)
class CasoAmplo:
    """O pior caso PLAUSÍVEL de uma tool, medido ao vivo pelos portões de tamanho e de teto."""

    tool: str
    args: dict[str, Any]
    # Caracteres medidos antes do conserto, para o histórico.
    antes: int | None = None
    # Args do portão de teto quando `args` não exercita o `limit`; sem isto, usa `args`.
    teto: dict[str, Any] | None = field(default=None)


def problemas_de_cobertura(
    tools: Sequence[str], tabelas: Sequence[TabelaDeCobertura], minimo_de_tools: int = 1
) -> list[str]:
    """Para cada tabela: tools sem item, tools citadas que não existem e ids repetidos. Vazio = coberto."""
    problemas: list[str] = []
    if len(tools) < minimo_de_tools:
        problemas.append(f"tools/list devolveu {len(tools)} tool(s), mínimo {minimo_de_tools} — a guarda passaria no vazio")
    anunciadas = set(tools)
    for t in tabelas:
        cobertas = set(t.cobre)
        problemas += [f"{t.onde}: nenhum item para {nome}" for nome in tools if nome not in cobertas]
        citadas = dict.fromkeys(t.cita if t.cita is not None else t.cobre)
        problemas += [f"{t.onde}: cita tool que não existe — {n}" for n in citadas if n not in anunciadas]
        if t.ids is not None:
            problemas += [f"{t.onde}: id repetido — {i}" for i, n in Counter(t.ids).items() if n > 1]
    return problemas


def problemas_de_gravacao(casos: Iterable[Any], pasta: Path) -> list[str]:
    """Todo caso tem gravação da MESMA chamada; nenhuma órfã; nenhuma em `.json` E `.json.gz`."""
    gravar = "python scripts/record_tool_fixtures.py {}"
    casos = list(casos)
    problemas: list[str] = []
    for c in casos:
        g = ler_gravacao(pasta / c.id)
        if g is None:
            problemas.append(f"{c.id}: sem gravação — {gravar.format(c.id)}")
        elif g["tool"] != c.tool or json.dumps(g["args"], sort_keys=True) != json.dumps(c.args, sort_keys=True):
            problemas.append(f"{c.id}: gravado para {g['tool']} {json.dumps(g['args'], ensure_ascii=False)} — o caso mudou, regravar: {gravar.format(c.id)}")
    arquivos = [p.name for p in pasta.iterdir() if p.name.endswith((".json", ".json.gz"))] if pasta.exists() else []
    bases = [a.removesuffix(".gz").removesuffix(".json") for a in arquivos]
    ids = {c.id for c in casos}
    problemas += [f"{b}: gravação sem caso — apagar" for b in sorted(set(bases)) if b not in ids]
    problemas += [f"{b}: gravado em .json E .json.gz — apagar o velho" for b, n in Counter(bases).items() if n > 1]
    return problemas


def limite_sem_paginador(
    limites: Mapping[str, LimiteDaTool], excecoes: Mapping[str, str] | None = None
) -> tuple[list[str], list[str]]:
    """Tools com `limit` e SEM parâmetro que alcance o que o teto corta (teto sem página = dado
    inalcançável), e as exceções que deixaram de ser necessárias."""
    excecoes = excecoes or {}
    sem_pagina = sorted(t for t, lim in limites.items() if lim.paginador is None and t not in excecoes)
    mortas = sorted(t for t in excecoes if t not in limites or limites[t].paginador is not None)
    return sem_pagina, mortas


def args_do_teto(caso: CasoAmplo, limite: LimiteDaTool, nome_do_limite: str = "limit") -> dict[str, Any]:
    """Os args do portão de teto: `teto` (ou `args`) com o limite = o máximo anunciado."""
    return {**(caso.teto if caso.teto is not None else caso.args), nome_do_limite: limite.maximo}
