"""Os casos de cada tool, com o CONTEÚDO conferido: a tabela única por trás de três das quatro camadas
de teste (plano do portfólio de 29/11/2026, aqui desde 04/12/2026; até então os testes por tool ou
batiam no portal sem conferir conteúdo, ou rodavam sobre uma fonte falsa escrita à mão):

- camada 1, guarda de cobertura (`tests/test_tool_coverage.py`): toda tool do `tools/list` tem caso
  aqui, gravação, consulta de escolha (4a) e pergunta de resposta (4b);
- camada 2, ao vivo (`tests/test_tools_live.py`): cada caso contra o portal real do SGB — vermelho lá e
  verde na reprodução = a FONTE mudou;
- camada 3, reprodução (`tests/test_tool_replay.py`): cada caso dentro do `pytest`, contra a resposta
  GRAVADA do portal (`tests/fixtures/tools/<id>.json[.gz]`, escrita só por
  `scripts/record_tool_fixtures.py`) — vermelho lá = o NOSSO código.

Argumentos fixos. O portal do SGB é cadastro, não série: um registro novo muda contagens. Por isso os
totais conferidos são os de recortes estáveis (uma UF, um município, um ponto), e a camada ao vivo
avisa quando a fonte cresce em vez de acusar o código.

Vários checks guardam os achados da sonda de 04/12/2026 (0.9.0): a página acima do que o cliente
recebe (o teto de `limit` era 1000), terras raras sem `offset` (só os 1000 primeiros de 2.383 eram
alcançáveis) e páginas cortadas na ordem física da fonte, sem ordem nossa.
"""

from __future__ import annotations

import re

from .casos import CasoDeTool, Json, contem, todos


def _crescentes(xs: list[Json]) -> None:
    ids = [x["id"] for x in xs]
    assert ids == sorted(ids), f"ids fora de ordem crescente: {ids[:10]}"


def _ocorrencias_ouro_mg(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["offset"]) == (1058, 50, 50)
    _crescentes(s["features"])
    assert s["features"][0]["id"] == 8148
    todos(s["features"], lambda f: f["uf"] == "MG" and "Ouro" in f["substance"], "ouro em MG")
    todos(s["features"], lambda f: f["coordinates"] is not None, "coordenadas em todas")
    # Pedido em minúsculas ("ouro"): os mesmos 1.058 de "Ouro" — o filtro ignora a caixa e o
    # acento (0.11.1). A WHERE à fonte é larga ('%__R_%') e o refino no cliente tira os vizinhos;
    # a proveniência diz quantos a URL devolve e quantos ficaram.
    contem(s["provenance"]["source_url"], "__R_", "a URL da proveniência leva o filtro")
    assert s["provenance"]["derived"] is True
    contem(s["provenance"]["derivation_note"], "1058 ficaram", "a nota do refino")


def _niobio_sem_acento(s: Json, _t: str) -> None:
    # "niobio" sem acento e em minúsculas: os mesmos 564 de "Nióbio" (medidos em 2026-12-17).
    assert s["total_count"] == 564
    todos(s["features"], lambda f: "Nióbio" in f["substance"], "toda ocorrência tem Nióbio")


def _terras_raras(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["offset"]) == (74, 74, 0)
    assert len(s["search_terms_used"]) == 13 and "Monazita" in s["search_terms_used"]
    termos = s["search_terms_used"]
    todos(s["features"], lambda f: any(t in (f["substance"] or "") for t in termos), "toda ocorrência por substância")
    _crescentes(s["features"])
    assert s["features"][0]["id"] == 7308 and s["features"][0]["economic_status"] == "Mina"


def _terras_raras_ultima_pagina(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["offset"]) == (2383, 103, 2280)
    _crescentes(s["features"])
    assert (s["features"][0]["id"], s["features"][-1]["id"]) == (64788, 75179)
    assert "Pegmatito" in s["search_terms_used"] and len(s["search_terms_used"]) == 19


def _detalhe(s: Json, _t: str) -> None:
    assert (s["id"], s["uf"], s["municipality"]) == (40362, "MG", "Passos")
    assert s["host_rocks"] == "Komatiíto" and s["enclosing_rocks"] == "Gnaisse"
    assert s["province"] == "São Francisco" and s["utilitarian_class"] == "Metais ferrosos"
    assert round(s["coordinates"]["lat"], 4) == -20.8657 and round(s["coordinates"]["lon"], 4) == -46.6504


def _substancias(s: Json, _t: str) -> None:
    assert s["count"] == 185 == len(s["substances"])
    assert s["substances"] == sorted(s["substances"]), "em ordem alfabética"
    assert s["substances"][0] == "Agalmatolito"
    for nome in ("Ouro", "Lítio", "Terras raras"):
        assert nome in s["substances"], nome


def _afloramentos(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["offset"]) == (1333, 33, 1300)
    _crescentes(s["features"])
    assert s["features"][0]["id"] == 503586 and s["features"][0]["registered_at"] == "2023-02-09"
    todos(s["features"], lambda f: (f["uf"], f["municipality"]) == ("MG", "Santa Bárbara"), "Santa Bárbara/MG")
    todos(s["features"], lambda f: f["registered_at"] is None or re.fullmatch(r"\d{4}-\d{2}-\d{2}", f["registered_at"]), "data ISO")


def _litologia_ponto(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["polygon_count"]) == (1, 1, 1)
    u = s["units"][0]
    assert (u["code"], u["name"], u["hierarchy"]) == ("A34bh", "Complexo Belo Horizonte", "Complexo")
    assert (u["age_min_ma"], u["age_max_ma"], u["eon_min"]) == (2500.1, 3200.0, "Arqueano")
    assert s["provenance"]["derived"] is True


def _litologia_quadrilatero(s: Json, _t: str) -> None:
    assert (s["total_count"], s["count"], s["offset"], s["polygon_count"]) == (75, 10, 0, 516)
    areas = [u["area_deg2"] for u in s["units"]]
    assert areas == sorted(areas, reverse=True), "da maior área para a menor"
    assert s["units"][0]["code"] == "NP3bsh" and s["units"][0]["name"] == "Formação Serra de Santa Helena"


def _search(s: Json, _t: str) -> None:
    assert s["results"] == [
        {
            "id": "subst:Terras raras",
            "title": "Terras raras — substância mineral (44 ocorrências)",
            "url": "https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query"
            "?where=SUBSTANCIAS+LIKE+%27%25Terras+raras%25%27&f=json",
        }
    ]


def _fetch_ocorrencia(s: Json, _t: str) -> None:
    assert s["id"] == "occ:40362"
    contem(s["title"], "(Passos, MG)", "título")
    contem(s["text"], "**Rochas hospedeiras:** Komatiíto", "texto")
    contem(s["url"], "ID_OCORRENCIA+%3D+40362", "url")


def _fetch_substancia(s: Json, _t: str) -> None:
    assert (s["id"], s["title"]) == ("subst:Lítio", "Lítio — substância mineral (75 ocorrências)")
    contem(s["text"], 'substance="Lítio"', "o texto ensina a busca")


TOOL_CASES: list[CasoDeTool] = [
    CasoDeTool(
        "ocorrencias-ouro-mg-pagina-2",
        "search_mineral_occurrences",
        {"substance": "ouro", "uf": "MG", "limit": 50, "offset": 50},
        ("ocorrencias",),
        "ouro em MG: a 2ª página de 50 continua a 1ª, em ordem de id, com o total (0.9.0); "
        "pedido em minúsculas acha o mesmo que \"Ouro\" (0.11.0)",
        _ocorrencias_ouro_mg,
    ),
    CasoDeTool(
        "ocorrencias-niobio-sem-acento",
        "search_mineral_occurrences",
        {"substance": "niobio", "limit": 5},
        ("ocorrencias",),
        "\"niobio\" sem acento acha as mesmas 564 ocorrências de \"Nióbio\" (0.11.1)",
        _niobio_sem_acento,
    ),
    CasoDeTool(
        "terras-raras-por-substancia",
        "search_rare_earth_occurrences",
        {},
        ("ocorrencias",),
        "as 74 ocorrências de terras raras pelos 13 termos de substância",
        _terras_raras,
    ),
    CasoDeTool(
        "terras-raras-com-rochas-ultima-pagina",
        "search_rare_earth_occurrences",
        {"include_related_rocks": True, "limit": 120, "offset": 2280},
        ("ocorrencias",),
        "com rochas hospedeiras são 2.383: o offset alcança a última página (era inalcançável, 0.9.0)",
        _terras_raras_ultima_pagina,
    ),
    CasoDeTool(
        "detalhe-ocorrencia-40362",
        "get_occurrence_details",
        {"occurrence_id": 40362},
        ("ocorrencias",),
        "a ocorrência de Passos/MG com rochas, província, classe e coordenadas",
        _detalhe,
    ),
    CasoDeTool(
        "substancias",
        "list_mineral_substances",
        {},
        ("ocorrencias",),
        "as 185 substâncias, em ordem alfabética, com a grafia que a busca exige",
        _substancias,
    ),
    CasoDeTool(
        "afloramentos-santa-barbara-ultima-pagina",
        "get_geological_outcrops",
        {"uf": "MG", "municipality": "santa barbara", "offset": 1300},
        ("afloramentos",),
        "pedido sem acento e em minúsculas, os mesmos 1.333 afloramentos de Santa Bárbara/MG: a última página, "
        "em ordem de id, data ISO",
        _afloramentos,
    ),
    CasoDeTool(
        "litologia-ponto-belo-horizonte",
        "get_lithology_by_area",
        {"lon": -43.9378, "lat": -19.9208},
        ("litoestratigrafia",),
        "sob Belo Horizonte, o Complexo Belo Horizonte (arqueano, 2.500–3.200 Ma)",
        _litologia_ponto,
    ),
    CasoDeTool(
        "litologia-quadrilatero-top-10",
        "get_lithology_by_area",
        {"bbox_xmin": -44.0, "bbox_ymin": -20.5, "bbox_xmax": -43.0, "bbox_ymax": -19.5, "limit": 10},
        ("litoestratigrafia",),
        "o Quadrilátero Ferrífero: 75 unidades de 516 polígonos, da maior área para a menor",
        _litologia_quadrilatero,
    ),
    CasoDeTool(
        "search-terras-raras",
        "search",
        {"query": "terras raras"},
        ("local",),
        "o contrato Deep Research acha a substância com o id que o fetch lê",
        _search,
    ),
    CasoDeTool(
        "fetch-ocorrencia-40362",
        "fetch",
        {"id": "occ:40362"},
        ("ocorrencias",),
        "o documento occ:<id> é lido do portal, com o texto legível e a URL citável",
        _fetch_ocorrencia,
    ),
    CasoDeTool(
        "fetch-substancia-litio",
        "fetch",
        {"id": "subst:Lítio"},
        ("local",),
        "o documento de uma substância sai da referência embutida, com a contagem",
        _fetch_substancia,
    ),
]
