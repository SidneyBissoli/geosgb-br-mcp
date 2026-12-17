"""Filtro de texto das buscas: sem olhar maiúsculas nem acento (0.11.1).

O portal do SGB compara texto como ele vem: `LIKE` diferencia caixa ("ouro"
achava zero e "Ouro" 1.073 no PA), o `UPPER` da fonte não casa letra
acentuada, e o termo sem o acento que a fonte grava ("Santa Barbara",
"Niobio") achava zero, devolvido como resposta válida. Medido em 2026-12-17.

O conserto tem dois passos, porque o termo sem acento não diz ONDE a fonte
põe o acento:

1. Na WHERE, cada letra que o português acentua (A, E, I, O, U, C) e cada
   caractere fora do ASCII vira o curinga `_` de um caractere, com `UPPER`
   na coluna: "Santa Barbara" vira `S_NT_ B_RB_R_` e casa "Santa Bárbara".
2. No cliente, o que voltou é refinado comparando os dois textos sem acento e
   sem caixa — o curinga deixa passar vizinhos ("OURO" como `__R_` pega
   "Turfa"), e o refino os tira.

Medido na fonte em 2026-12-17: para o nome inteiro o curinga não traz nada a
mais (`UF='MG' AND UPPER(MUNICIPIO) LIKE 'S_NT_ B_RB_R_'` = 1.333, os mesmos
de "Santa Bárbara"); por trecho, termo curto traz mais (`'%__R_%'` no PA =
1.729 para os 1.073 de Ouro), que o refino corta. A fonte não pagina, então
toda busca já baixava tudo o que casa e cortava no cliente.
"""

import unicodedata

# Letras que o português acentua (á à â ã é ê í ó ô õ ú ü ç), sem acento e em
# maiúscula. O termo do usuário pode vir sem o acento que a fonte grava.
_LETRAS_ACENTUAVEIS = frozenset("AEIOUC")


def sem_acento(texto: str) -> str:
    """`texto` em maiúsculas e sem diacríticos: "Santa Bárbara" -> "SANTA BARBARA"."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).upper()


def _padrao(termo: str) -> str:
    """Miolo do LIKE: letra acentuável ou fora do ASCII vira `_`; aspa escapada."""
    padrao = "".join(
        "_" if c in _LETRAS_ACENTUAVEIS or not c.isascii() else c
        for c in sem_acento(termo)
    )
    return padrao.replace("'", "''")


def where_trecho(coluna: str, termo: str) -> str:
    """WHERE larga para `termo` em qualquer trecho de `coluna` (refinar com `casa_trecho`)."""
    return f"UPPER({coluna}) LIKE '%{_padrao(termo)}%'"


def where_nome(coluna: str, termo: str) -> str:
    """WHERE larga para `coluna` igual a `termo` inteiro, sem `%`: "Santa Bárbara" não pega
    "Santa Bárbara do Leste" (refinar com `casa_nome`)."""
    return f"UPPER({coluna}) LIKE '{_padrao(termo)}'"


def grafias_da_fonte(termo: str, vocabulario: list[str]) -> list[str]:
    """Os trechos do vocabulário da fonte que são `termo` sem olhar maiúsculas nem acento.

    "ouro" com o vocabulário de substâncias dá ["Ouro"]; "niobio", ["Nióbio"]. Com essas
    grafias a WHERE vai exata (`where_grafias`) em vez de larga: a busca nacional de "ouro"
    baixa 4.478 registros, não os 19.717 do curinga (3–4 s contra 8–12 s, medido em
    2026-12-17). Lista vazia quando nenhuma grafia contém o termo.
    """
    alvo = sem_acento(termo)
    trechos: set[str] = set()
    for grafia in vocabulario:
        base = sem_acento(grafia)
        if not alvo or len(base) != len(grafia):
            # Tirar o acento não mudou o comprimento em nenhuma grafia medida; se mudar,
            # o recorte desalinha — essa grafia fica de fora e a WHERE larga cobre.
            continue
        inicio = base.find(alvo)
        while inicio != -1:
            trechos.add(grafia[inicio : inicio + len(alvo)])
            inicio = base.find(alvo, inicio + 1)
    return sorted(trechos)


def where_grafias(coluna: str, grafias: list[str]) -> str:
    """WHERE exata: qualquer das `grafias` em algum trecho de `coluna`, sem olhar maiúsculas
    (a letra acentuada vira `_`, porque o UPPER da fonte não a casa)."""
    def miolo(g: str) -> str:
        return "".join(c if c.isascii() else "_" for c in g.upper()).replace("'", "''")

    partes = [f"UPPER({coluna}) LIKE '%{miolo(g)}%'" for g in grafias]
    return partes[0] if len(partes) == 1 else "(" + " OR ".join(partes) + ")"


# O refino só tira o que PROVADAMENTE não casa: valor ausente (`None`) fica,
# porque a fonte já o devolveu sob a WHERE — o portal real não devolve
# município nulo para uma WHERE de município; quem devolve é cenário sintético.


def casa_trecho(valor: str | None, termo: str) -> bool:
    """`termo` aparece em `valor`, sem olhar maiúsculas nem acento (`None` fica)."""
    return valor is None or sem_acento(termo) in sem_acento(valor)


def casa_nome(valor: str | None, termo: str) -> bool:
    """`valor` é `termo` inteiro, sem olhar maiúsculas nem acento (`None` fica)."""
    return valor is None or sem_acento(valor) == sem_acento(termo)


def nota_do_refino(na_fonte: int, mantidos: int) -> str | None:
    """Nota de proveniência quando o refino tirou registros que a URL da fonte devolve."""
    if mantidos == na_fonte:
        return None
    return (
        f"A URL da fonte devolve {na_fonte} registros; {mantidos} ficaram depois de comparar "
        "o texto pedido sem olhar maiúsculas nem acento (a consulta à fonte troca cada vogal "
        "e o c do termo pelo curinga de um caractere, que deixa passar vizinhos)."
    )
