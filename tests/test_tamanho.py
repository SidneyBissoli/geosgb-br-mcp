"""Portões de tamanho e de teto, AO VIVO (atrás de `INTEGRATION_TESTS=1`): o pior caso plausível de
cada tool (`support/casos_amplos.py`) cabe no que o cliente recebe (`LIMITE_RESPOSTA_CARACTERES`,
~80 mil caracteres) com o `limit` padrão E com o máximo anunciado no `inputSchema`.

Até 0.9.0 o teto era 1000 e a página passava de 440 mil caracteres (afloramentos do Quadrilátero) —
o cliente recebia o começo e nunca o fim. Medição ao vivo porque o pior caso é o da fonte de hoje.
"""

from __future__ import annotations

import pytest

from .conftest import ENDPOINTS_MEDIDOS, FONTE_INDISPONIVEL, TITULO_FONTE_INDISPONIVEL
from .support.casos_amplos import CASOS_AMPLOS
from .support.cliente import chamar_tool, limites_das_tools
from .support.gravacao import gravar
from .support.guardas import LIMITE_RESPOSTA_CARACTERES, args_do_teto


async def _medir(tool: str, args: dict, monkeypatch, request) -> int:
    with gravar(monkeypatch) as g:
        r = await chamar_tool(tool, args)
    if r.is_error and g.falhas:
        request.config.stash[FONTE_INDISPONIVEL].append(f"tamanho:{tool}")
        pytest.skip(f"{TITULO_FONTE_INDISPONIVEL}: {', '.join(g.falhas)}")
    if g.interacoes:
        request.config.stash[ENDPOINTS_MEDIDOS].append(f"tamanho:{tool}")
    assert not r.is_error, r.texto[:500]
    return len(r.texto)


@pytest.mark.parametrize("caso", CASOS_AMPLOS, ids=[c.tool for c in CASOS_AMPLOS])
async def test_pior_caso_cabe(caso, monkeypatch, request):
    n = await _medir(caso.tool, caso.args, monkeypatch, request)
    assert n < LIMITE_RESPOSTA_CARACTERES, f"{n} caracteres (antes do conserto: {caso.antes})"


@pytest.mark.parametrize("caso", CASOS_AMPLOS, ids=[c.tool for c in CASOS_AMPLOS])
async def test_pior_caso_no_teto_do_limit_cabe(caso, monkeypatch, request):
    limites = await limites_das_tools()
    if caso.tool not in limites:
        pytest.skip("a tool não anuncia limit")
    lim = limites[caso.tool]
    n = await _medir(caso.tool, args_do_teto(caso, lim), monkeypatch, request)
    assert n < LIMITE_RESPOSTA_CARACTERES, f"{n} caracteres com limit={lim.maximo}"
