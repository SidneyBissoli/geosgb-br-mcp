"""Camada 3 das quatro: cada caso de `support/tool_cases.py` contra a resposta GRAVADA do portal
(offline, roda a cada push). Vermelho aqui = o NOSSO código mudou o que a tool faz com a mesma fonte.

A reprodução casa método + URL + corpo: pedido que não foi gravado reprova com a URL (a tool passou a
perguntar outra coisa ao portal — regravar com `scripts/record_tool_fixtures.py <id>` se foi de
propósito), e ida gravada que ninguém consumiu também reprova. Os portões de tamanho valem aqui também:
nenhuma resposta passa de `LIMITE_RESPOSTA_CARACTERES`, e lista cortada por `limit` traz o total.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from geosgb_mcp import client as client_module

from .support.cliente import chamar_tool_ou_falhar, limites_das_tools
from .support.gravacao import ler_gravacao, reproduzir
from .support.guardas import LIMITE_RESPOSTA_CARACTERES
from .support.tool_cases import TOOL_CASES

PASTA = Path(__file__).parent / "fixtures" / "tools"


@pytest.fixture(autouse=True)
def sem_espera_de_retentativa(monkeypatch):
    # Pedido sem gravação vira erro de conexão, que o cliente retenta com espera de 2 s × tentativa:
    # sem isto, uma reprovação levaria segundos à toa.
    monkeypatch.setattr(client_module.GeoSGBClient, "__init__", _sem_espera(client_module.GeoSGBClient.__init__))


def _sem_espera(init):
    def novo(self, *a, **kw):
        init(self, *a, **kw)
        self.retry_delay = 0.0

    return novo


@pytest.mark.parametrize("caso", TOOL_CASES, ids=[c.id for c in TOOL_CASES])
async def test_caso_reproduzido(caso, monkeypatch):
    g = ler_gravacao(PASTA / caso.id)
    assert g is not None, f"sem gravação — python scripts/record_tool_fixtures.py {caso.id}"
    with reproduzir(monkeypatch, g["interacoes"]) as rep:
        r = await chamar_tool_ou_falhar(caso.tool, caso.args)
    assert rep.nao_gravados == [], "a tool pediu ao portal o que não foi gravado"
    caso.check(r.estruturado, r.texto)
    assert rep.pendentes() == [], "idas gravadas que a tool não fez"
    assert len(r.texto) < LIMITE_RESPOSTA_CARACTERES, f"{len(r.texto)} caracteres — pagine ou filtre"
    if caso.tool in await limites_das_tools():
        s = r.estruturado
        assert isinstance(s.get("total_count"), int) and s["total_count"] >= s["count"], "lista cortada sem total"
