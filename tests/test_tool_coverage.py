"""Camada 1 das quatro: a guarda de cobertura, derivada do `tools/list` (offline, roda a cada push).

Toda tool anunciada tem caso de conteúdo (`support/tool_cases.py`), gravação em dia da MESMA chamada
(`fixtures/tools/`), consulta de escolha de tool (4a, `evals/queries.py`), pergunta de resposta (4b,
`evals/answers.py`) e caso amplo dos portões de tamanho (`support/casos_amplos.py`). E o inverso: nada
cita tool que não existe mais. Toda tool com `limit` tem `offset` — teto sem página é dado inalcançável
(terras raras ficou assim até 0.9.0).
"""

from __future__ import annotations

from pathlib import Path

from evals.answers import ANSWER_QUESTIONS
from evals.queries import FIXTURES

from .support.casos_amplos import CASOS_AMPLOS
from .support.cliente import limites_das_tools, nomes_das_tools
from .support.guardas import (
    TabelaDeCobertura,
    limite_sem_paginador,
    problemas_de_cobertura,
    problemas_de_gravacao,
)
from .support.tool_cases import TOOL_CASES

PASTA = Path(__file__).parent / "fixtures" / "tools"


async def test_toda_tool_tem_caso_gravacao_consulta_pergunta_e_caso_amplo():
    tools = await nomes_das_tools()
    tabelas = [
        TabelaDeCobertura("tool_cases", [c.tool for c in TOOL_CASES], ids=[c.id for c in TOOL_CASES]),
        TabelaDeCobertura(
            "evals/queries (4a)",
            [t for f in FIXTURES for t in f.expected_tools],
            ids=[f.id for f in FIXTURES],
        ),
        TabelaDeCobertura(
            "evals/answers (4b)",
            [q.tool for q in ANSWER_QUESTIONS],
            cita=[t for q in ANSWER_QUESTIONS for t in (q.tool, *q.also_ok)],
            ids=[q.id for q in ANSWER_QUESTIONS],
        ),
        TabelaDeCobertura("casos_amplos", [c.tool for c in CASOS_AMPLOS]),
    ]
    assert problemas_de_cobertura(tools, tabelas, minimo_de_tools=8) == []


def test_todo_caso_tem_gravacao_em_dia():
    assert problemas_de_gravacao(TOOL_CASES, PASTA) == []


def test_caso_cita_fonte_conhecida():
    conhecidas = {"ocorrencias", "afloramentos", "litoestratigrafia", "local"}
    assert [c.id for c in TOOL_CASES if not c.fontes or set(c.fontes) - conhecidas] == []


async def test_toda_tool_com_limit_tem_offset():
    limites = await limites_das_tools()
    assert len(limites) == 4, sorted(limites)
    assert limite_sem_paginador(limites) == ([], [])
