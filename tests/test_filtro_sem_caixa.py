"""Os filtros de texto ignoram a caixa, não o acento (ocorrências em 0.11.0, afloramentos em 0.11.1).

O LIKE do portal diferencia caixa: "ouro" achava zero e "Ouro" 1.073 no PA (2026-12-17), e o
zero voltava como resposta válida. A WHERE passa a comparar UPPER dos dois lados, com `_` no
lugar de cada letra fora do ASCII (o UPPER da fonte não casa letra acentuada). O que ainda zera
em silêncio — o termo sem o acento que a fonte grava — leva nota.
"""

from __future__ import annotations

from geosgb_mcp.tools.occurrences import aviso_de_zero, igual_sem_caixa, like_sem_caixa


def test_caixa_some_dos_dois_lados() -> None:
    assert like_sem_caixa("SUBSTANCIAS", "ouro") == "UPPER(SUBSTANCIAS) LIKE '%OURO%'"
    assert like_sem_caixa("SUBSTANCIAS", "Ouro") == like_sem_caixa("SUBSTANCIAS", "OURO")


def test_letra_acentuada_vira_curinga_de_um_caractere() -> None:
    # Medido na fonte: UPPER(SUBSTANCIAS) LIKE '%NI_BIO%' acha os 564 de "Nióbio".
    assert like_sem_caixa("SUBSTANCIAS", "nióbio") == "UPPER(SUBSTANCIAS) LIKE '%NI_BIO%'"
    assert like_sem_caixa("MUNICIPIO", "Santa Bárbara") == "UPPER(MUNICIPIO) LIKE '%SANTA B_RBARA%'"


def test_aspa_simples_segue_escapada() -> None:
    assert like_sem_caixa("MUNICIPIO", "Olho d'Água") == "UPPER(MUNICIPIO) LIKE '%OLHO D''_GUA%'"


def test_nota_so_no_zero_de_termo_sem_acento() -> None:
    assert aviso_de_zero(0, "Niobio", None) is not None
    assert aviso_de_zero(0, None, "Santa Barbara") is not None
    # Com achados, sem termo de texto, ou com o acento já no termo: o zero é da fonte.
    assert aviso_de_zero(3, "Niobio", None) is None
    assert aviso_de_zero(0, None, None) is None
    assert aviso_de_zero(0, "Nióbio", None) is None


def test_municipio_de_afloramento_casa_o_nome_inteiro_sem_caixa() -> None:
    # Medido na fonte em 2026-12-17: MUNICIPIO = 'belo horizonte' zerava (6 com a caixa da
    # fonte); UPPER(MUNICIPIO) LIKE 'SANTA B_RBARA' acha os mesmos 1.403 da igualdade exata,
    # e sem `%` não pega "Santa Bárbara do Leste".
    assert igual_sem_caixa("MUNICIPIO", "belo horizonte") == "UPPER(MUNICIPIO) LIKE 'BELO HORIZONTE'"
    assert igual_sem_caixa("MUNICIPIO", "Santa Bárbara") == "UPPER(MUNICIPIO) LIKE 'SANTA B_RBARA'"
    assert igual_sem_caixa("MUNICIPIO", "Olho d'Água") == "UPPER(MUNICIPIO) LIKE 'OLHO D''_GUA'"
