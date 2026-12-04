"""Camada 2 das quatro: cada caso de `support/tool_cases.py` contra o portal REAL do SGB (atrás de
`INTEGRATION_TESTS=1`, no executor do desktop). Vermelho aqui e verde na reprodução = a FONTE mudou
(um registro novo, um campo renomeado): regravar com `scripts/record_tool_fixtures.py` depois de
conferir que a mudança é da fonte.

Portal fora não é deriva: a tool que erra com falha de rede (conexão, tempo, 5xx) é pulada e anotada
como "Fonte indisponível", como no contrato de endpoints — e o conftest sai 3 se nada foi medido.
Os casos locais (`fontes == ("local",)`) não vão à rede e não contam como medição.
"""

from __future__ import annotations

import pytest

from .conftest import ENDPOINTS_MEDIDOS, FONTE_INDISPONIVEL, TITULO_FONTE_INDISPONIVEL
from .support.cliente import chamar_tool
from .support.gravacao import gravar
from .support.tool_cases import TOOL_CASES


@pytest.mark.parametrize("caso", TOOL_CASES, ids=[c.id for c in TOOL_CASES])
async def test_caso_ao_vivo(caso, monkeypatch, request):
    with gravar(monkeypatch) as g:
        r = await chamar_tool(caso.tool, caso.args)
    remota = caso.fontes != ("local",)
    if r.is_error and g.falhas:
        request.config.stash[FONTE_INDISPONIVEL].append(f"tool:{caso.id}")
        pytest.skip(f"{TITULO_FONTE_INDISPONIVEL}: {', '.join(g.falhas)}")
    if remota:
        request.config.stash[ENDPOINTS_MEDIDOS].append(f"tool:{caso.id}")
    assert not r.is_error, r.texto[:500]
    caso.check(r.estruturado, r.texto)
