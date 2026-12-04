"""Os casos amplos dos portões de tamanho e de teto (`tests/test_tamanho.py`): o pior caso PLAUSÍVEL de
cada tool; a guarda de cobertura exige um para toda tool. `antes` = caracteres medidos na sonda de
04/12/2026 com o teto antigo de `limit` (1000), quando o caso o exercita.
"""

from __future__ import annotations

from .guardas import CasoAmplo

# O retângulo de 1°×1° mais denso medido (Quadrilátero Ferrífero, MG): 9.472 afloramentos.
QUADRILATERO = {"bbox_xmin": -44.0, "bbox_ymin": -20.5, "bbox_xmax": -43.0, "bbox_ymax": -19.5}
# O teto de 25 graus quadrados da litologia, no centro de MG: 247 unidades, 5.562 polígonos.
CENTRO_DE_MG_25 = {"bbox_xmin": -47.0, "bbox_ymin": -21.0, "bbox_xmax": -42.0, "bbox_ymax": -16.0}

CASOS_AMPLOS: list[CasoAmplo] = [
    # Ouro em MG: 1.058 ocorrências.
    CasoAmplo("search_mineral_occurrences", {"substance": "Ouro", "uf": "MG"}, antes=350_572),
    # Com as rochas hospedeiras: 2.383 ocorrências, 96% pegmatitos.
    CasoAmplo("search_rare_earth_occurrences", {"include_related_rocks": True}, antes=341_998),
    CasoAmplo("get_occurrence_details", {"occurrence_id": 40362}),
    CasoAmplo("list_mineral_substances", {}),
    CasoAmplo("get_geological_outcrops", QUADRILATERO, antes=427_302),
    CasoAmplo("get_lithology_by_area", CENTRO_DE_MG_25, antes=159_161),
    # Termo genérico: casa as substâncias e as províncias e chega ao corte de 10 resultados.
    CasoAmplo("search", {"query": "mineral"}),
    CasoAmplo("fetch", {"id": "prov:São Francisco"}),
]
