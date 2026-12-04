"""Consultas da avaliação de ESCOLHA de tool (camada 4a): para cada pergunta, as tools aceitas como
primeira escolha. O sinal offline é a guarda de cobertura (`tests/test_tool_coverage.py`): toda tool
tem consulta, e nenhuma consulta cita tool que não existe. A rodada com modelo (`run_selection.py`)
COBRA a API da Anthropic e só roda com pedido do dono.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvalFixture:
    id: str
    query: str
    expected_tools: tuple[str, ...]
    note: str = ""


FIXTURES: list[EvalFixture] = [
    EvalFixture("occ-01", "Onde há ocorrências de ouro em Minas Gerais?", ("search_mineral_occurrences",)),
    EvalFixture(
        "occ-02",
        "Liste as minas de nióbio cadastradas pelo Serviço Geológico do Brasil.",
        ("search_mineral_occurrences",),
        "Substância e status econômico são filtros da busca geral.",
    ),
    EvalFixture(
        "ree-01",
        "Quais ocorrências de terras raras existem no Brasil?",
        ("search_rare_earth_occurrences",),
        "Terras raras têm tool própria, com os 13 termos de substância.",
    ),
    EvalFixture(
        "ree-02",
        "Mostre as ocorrências de monazita e de rochas típicas de ETR, como carbonatitos, na Bahia.",
        ("search_rare_earth_occurrences",),
    ),
    EvalFixture("det-01", "Me dê os detalhes completos da ocorrência mineral de ID 40362.", ("get_occurrence_details", "fetch")),
    EvalFixture(
        "det-02",
        "Qual é a rocha encaixante e a classe utilitária da ocorrência 8148 do SGB?",
        ("get_occurrence_details", "fetch"),
    ),
    EvalFixture("sub-01", "Que substâncias minerais posso pesquisar no banco do SGB?", ("list_mineral_substances",)),
    EvalFixture(
        "sub-02",
        "Como o cadastro do SGB grafa o nome do lítio? Preciso da grafia exata para filtrar.",
        ("list_mineral_substances", "search"),
    ),
    EvalFixture("aflo-01", "Quais afloramentos geológicos foram descritos em Santa Bárbara, MG?", ("get_geological_outcrops",)),
    EvalFixture(
        "aflo-02",
        "Que pontos de observação de rocha em campo existem entre as longitudes -44 e -43 e latitudes -20,5 e -19,5?",
        ("get_geological_outcrops",),
    ),
    EvalFixture(
        "lito-01",
        "Que unidade geológica está sob Belo Horizonte (lat -19,92, lon -43,94)?",
        ("get_lithology_by_area",),
    ),
    EvalFixture(
        "lito-02",
        "Quais formações e grupos geológicos ocorrem no Quadrilátero Ferrífero?",
        ("get_lithology_by_area",),
    ),
    EvalFixture(
        "search-01",
        "Procure no catálogo do GeoSGB documentos sobre a província mineral do São Francisco.",
        ("search",),
        "Pedido de catálogo/documento é o contrato Deep Research.",
    ),
    EvalFixture("search-02", "Busque no índice do GeoSGB por 'cobre'.", ("search",)),
    EvalFixture("fetch-01", "Abra o documento subst:Ouro do GeoSGB.", ("fetch",)),
    EvalFixture("fetch-02", "Leia o documento de id occ:40362.", ("fetch", "get_occurrence_details")),
]
