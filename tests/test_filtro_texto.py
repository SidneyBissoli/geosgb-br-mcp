"""O filtro de texto das buscas não olha maiúsculas nem acento (0.11.1; ver tools/texto.py).

Até 0.11.0, "Santa Barbara" e "Niobio" achavam zero — a fonte grava "Santa Bárbara" e
"Nióbio" —, e o zero voltava como resposta válida. Medido na fonte em 2026-12-17.
"""

from __future__ import annotations

from geosgb_mcp.tools.texto import (
    casa_nome,
    grafias_da_fonte,
    casa_trecho,
    nota_do_refino,
    sem_acento,
    where_grafias,
    where_nome,
    where_trecho,
)


def test_sem_acento_tira_diacritico_e_caixa() -> None:
    assert sem_acento("Santa Bárbara") == sem_acento("santa barbara") == "SANTA BARBARA"
    assert sem_acento("Nióbio") == "NIOBIO"
    assert sem_acento("Cação") == "CACAO"


def test_where_troca_letra_acentuavel_pelo_curinga() -> None:
    # Medido: UF='MG' AND UPPER(MUNICIPIO) LIKE 'S_NT_ B_RB_R_' = 1.333, os de "Santa Bárbara".
    assert where_nome("MUNICIPIO", "Santa Barbara") == "UPPER(MUNICIPIO) LIKE 'S_NT_ B_RB_R_'"
    # Com ou sem acento no termo, a mesma WHERE.
    assert where_nome("MUNICIPIO", "santa bárbara") == where_nome("MUNICIPIO", "Santa Barbara")
    assert where_trecho("SUBSTANCIAS", "Niobio") == "UPPER(SUBSTANCIAS) LIKE '%N__B__%'"
    assert where_trecho("SUBSTANCIAS", "nióbio") == where_trecho("SUBSTANCIAS", "Niobio")


def test_aspa_simples_segue_escapada() -> None:
    assert where_nome("MUNICIPIO", "Olho d'Água") == "UPPER(MUNICIPIO) LIKE '_LH_ D''_G__'"


def test_refino_casa_sem_caixa_nem_acento_e_tira_vizinhos() -> None:
    assert casa_nome("Santa Bárbara", "santa barbara")
    assert not casa_nome("Santa Bárbara do Leste", "santa barbara"), "nome inteiro, não trecho"
    assert not casa_nome("Santo Barbaro", "santa barbara"), "o curinga deixa passar; o refino tira"
    assert casa_trecho("Ouro, Prata", "ouro")
    assert casa_trecho("Nióbio, Tântalo", "niobio")
    assert not casa_trecho("Turfa", "ouro"), "'%__R_%' pega Turfa; o refino tira"
    # Valor ausente fica: a fonte já o devolveu sob a WHERE; o refino só tira o que não casa.
    assert casa_nome(None, "x") and casa_trecho(None, "x")


def test_nota_so_quando_o_refino_tira_registros() -> None:
    assert nota_do_refino(1073, 1073) is None
    nota = nota_do_refino(1729, 1073)
    assert nota is not None and "1729" in nota and "1073" in nota


def test_grafias_da_fonte_acham_o_acento_do_vocabulario() -> None:
    vocabulario = ["Nióbio", "Ouro", "Prata", "Turfa", "Terras raras"]
    assert grafias_da_fonte("niobio", vocabulario) == ["Nióbio"]
    assert grafias_da_fonte("OURO", vocabulario) == ["Ouro"]
    assert grafias_da_fonte("rara", vocabulario) == ["rara"]
    assert grafias_da_fonte("diamante", vocabulario) == []


def test_where_grafias_e_exata() -> None:
    assert where_grafias("SUBSTANCIAS", ["Ouro"]) == "UPPER(SUBSTANCIAS) LIKE '%OURO%'"
    assert where_grafias("SUBSTANCIAS", ["Nióbio", "Niobio"]) == (
        "(UPPER(SUBSTANCIAS) LIKE '%NI_BIO%' OR UPPER(SUBSTANCIAS) LIKE '%NIOBIO%')"
    )


async def test_substancia_usa_as_grafias_so_com_a_lista_em_memoria() -> None:
    from geosgb_mcp.tools import occurrences as o

    o._substances_cache.clear()
    try:
        assert o._where_substancia("ouro") == "UPPER(SUBSTANCIAS) LIKE '%__R_%'", "fria: larga"
        o._substances_cache.store(["Nióbio", "Ouro"], "2026-12-17T00:00:00Z")
        assert o._where_substancia("ouro") == "UPPER(SUBSTANCIAS) LIKE '%OURO%'", "quente: exata"
        assert o._where_substancia("niobio") == "UPPER(SUBSTANCIAS) LIKE '%NI_BIO%'"
        assert o._where_substancia("cobre") == "UPPER(SUBSTANCIAS) LIKE '%__BR_%'", "fora da lista: larga (o C vira curinga pelo ç)"
    finally:
        o._substances_cache.clear()
