"""`search` e `fetch` do contrato Deep Research da OpenAI (desde 0.8.0).

Como uis, ilo, bcb, ibge e senado — lá pela fábrica `registerDeepResearchTools`
do `@sbissoli/mcp-search` (TypeScript, mcp-br-commons); aqui, porte fiel do que
importa do pacote para um servidor Python: o ranqueamento de `rank.ts` (mesmos
pesos, mesmo tokenizador, mesmas stopwords), as descrições em inglês e o
envelope (envelope.deep_research_result).

O acervo do `search` é a referência OFFLINE (data/reference.json, gerada por
scripts/gerar_referencia.py): as 185 substâncias e as 9 províncias minerais da
camada "Ocorrências minerais". Buscar não vai à fonte. O `fetch` lê três
espécies de id:

- `subst:<nome>` e `prov:<nome>` — documento montado da referência, offline;
- `occ:<ID>` — UMA ocorrência, ao vivo (`get_occurrence_details`). Esses ids
  não saem do `search` (seria preciso ir à fonte para listá-los): vêm do campo
  `id` das tools de ocorrência, prefixado.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from importlib.resources import files
from typing import Any

from .provenance import build_provenance

DEFAULT_LIMIT = 10

_WEIGHTS = {"id": 10, "title": 3, "keywords": 2, "text": 1}
_COVERAGE_BONUS = 10
_PHRASE_BONUS = 5
_PREFIX_MIN = 3
_STOPWORDS = frozenset(
    "a o as os um uma uns umas de da do das dos e em no na nos nas ao aos por para "
    "com sem que ou the of in and for by".split()
)

DERIVATION_NOTE = (
    "Contagem de ocorrências por substância e por província, feita sobre a camada "
    "inteira por scripts/gerar_referencia.py e guardada no pacote; uma ocorrência "
    "com várias substâncias conta uma vez para cada uma."
)


def normalize_text(value: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def tokenize(value: str) -> list[str]:
    vistos: dict[str, None] = {}
    for token in re.split(r"[^a-z0-9]+", normalize_text(value)):
        if len(token) >= 2 and token not in _STOPWORDS:
            vistos.setdefault(token, None)
    return list(vistos)


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    url: str
    keywords: tuple[str, ...] = ()
    text: str = ""
    # Tudo o que o `fetch` precisa para montar o documento.
    kind: str = ""
    name: str = ""
    occurrences: int = 0
    _tokens: dict[str, list[str]] = field(default_factory=dict, compare=False, repr=False)

    def tokens(self, campo: str) -> list[str]:
        if campo not in self._tokens:
            fonte = {
                "id": self.id,
                "title": self.title,
                "keywords": " ".join(self.keywords),
                "text": self.text,
            }[campo]
            self._tokens[campo] = tokenize(fonte)
        return self._tokens[campo]


def _field_hit(tokens: list[str], token: str) -> float:
    melhor = 0.0
    for candidato in tokens:
        if candidato == token:
            return 1.0
        if len(token) >= _PREFIX_MIN and candidato.startswith(token):
            melhor = 0.5
    return melhor


def _score(entry: Entry, query_norm: str, query_tokens: list[str]) -> float:
    total = 0.0
    cobertos = 0
    id_norm = normalize_text(entry.id)
    for token in query_tokens:
        hit_id = 1.0 if id_norm == token else _field_hit(entry.tokens("id"), token)
        parcial = (
            hit_id * _WEIGHTS["id"]
            + _field_hit(entry.tokens("title"), token) * _WEIGHTS["title"]
            + _field_hit(entry.tokens("keywords"), token) * _WEIGHTS["keywords"]
            + _field_hit(entry.tokens("text"), token) * _WEIGHTS["text"]
        )
        if parcial > 0:
            cobertos += 1
            total += parcial
    if cobertos == 0:
        return 0.0
    total += cobertos * _COVERAGE_BONUS
    if len(query_norm) >= _PREFIX_MIN and query_norm in normalize_text(entry.title):
        total += _PHRASE_BONUS
    return total


# --- A referência offline -------------------------------------------------


@lru_cache(maxsize=1)
def reference() -> dict[str, Any]:
    """data/reference.json, lido uma vez por processo."""
    texto = files("geosgb_mcp").joinpath("data/reference.json").read_text(encoding="utf-8")
    return json.loads(texto)


def guide_text() -> str:
    return files("geosgb_mcp").joinpath("data/guide.md").read_text(encoding="utf-8")


def substance_where(nome: str) -> str:
    # Mesma WHERE que search_mineral_occurrences monta para `substance`.
    return f"SUBSTANCIAS LIKE '%{nome.replace(chr(39), chr(39) * 2)}%'"


def province_where(nome: str) -> str:
    return f"PROVINCIA = '{nome.replace(chr(39), chr(39) * 2)}'"


@lru_cache(maxsize=1)
def corpus() -> tuple[Entry, ...]:
    from .provenance import query_url

    ref = reference()
    data = ref["generated_at"][:10]
    entradas: list[Entry] = []
    for s in ref["substances"]:
        nome, n = s["name"], s["occurrences"]
        entradas.append(
            Entry(
                id=f"subst:{nome}",
                title=f"{nome} — substância mineral ({n} ocorrências)",
                url=query_url("ocorrencias", substance_where(nome)),
                keywords=("substancia", "mineral", "ocorrencia"),
                text=f"Substância mineral {nome} na camada Ocorrências minerais do GeoSGB, "
                f"{n} ocorrências em {data}.",
                kind="substance",
                name=nome,
                occurrences=n,
            )
        )
    for p in ref["provinces"]:
        nome, n = p["name"], p["occurrences"]
        entradas.append(
            Entry(
                id=f"prov:{nome}",
                title=f"{nome} — província mineral ({n} ocorrências)",
                url=query_url("ocorrencias", province_where(nome)),
                keywords=("provincia", "geologica", "estrutural"),
                text=f"Província mineral {nome} na camada Ocorrências minerais do GeoSGB, "
                f"{n} ocorrências em {data}.",
                kind="province",
                name=nome,
                occurrences=n,
            )
        )
    return tuple(entradas)


def reference_provenance(where: str = "1=1") -> dict[str, Any]:
    """Bloco da referência offline: `retrieved_at` é a data da geração (a ida
    ORIGINAL à fonte), `served_from_cache` true e `derived` true (contagens)."""
    ref = reference()
    return build_provenance(
        "ocorrencias",
        where,
        retrieved_at=ref["generated_at"],
        served_from_cache=True,
        derived=True,
        derivation_note=DERIVATION_NOTE,
    )


def search(query: str, limit: int = DEFAULT_LIMIT) -> list[dict[str, str]]:
    query_norm = normalize_text(query)
    query_tokens = tokenize(query)
    if limit <= 0 or not query_tokens:
        return []
    pontuados = [
        (s, ordem, e)
        for ordem, e in enumerate(corpus())
        if (s := _score(e, query_norm, query_tokens)) > 0
    ]
    pontuados.sort(key=lambda t: (-t[0], t[1]))
    return [{"id": e.id, "title": e.title, "url": e.url} for _, _, e in pontuados[:limit]]


def offline_document(doc_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """(documento do contrato, dado com proveniência) para `subst:`/`prov:`; None se não existe."""
    entry = next((e for e in corpus() if e.id == doc_id), None)
    if entry is None:
        return None
    ref = reference()
    data = ref["generated_at"][:10]
    if entry.kind == "substance":
        where = substance_where(entry.name)
        texto = (
            f"# {entry.name}\n\n"
            f"Substância mineral cadastrada na camada \"Ocorrências minerais\" do GeoSGB "
            f"(Serviço Geológico do Brasil). Aparece em **{entry.occurrences}** ocorrências "
            f"(contagem da referência gerada em {data}, sobre {ref['source']['records_read']} "
            "registros; uma ocorrência com várias substâncias conta para cada uma).\n\n"
            f"Para listar as ocorrências: `search_mineral_occurrences` com "
            f"`substance=\"{entry.name}\"` (a grafia é a da fonte — o filtro é sensível a "
            "caixa e acento), opcionalmente com `uf`, `municipality`, `economic_status` "
            "ou um bbox. Cada ocorrência tem um `id`, que `fetch` lê como "
            "`occ:<id>`."
        )
    else:
        where = province_where(entry.name)
        texto = (
            f"# Província {entry.name}\n\n"
            f"Província mineral (campo PROVINCIA) da camada \"Ocorrências minerais\" do "
            f"GeoSGB (Serviço Geológico do Brasil), com **{entry.occurrences}** ocorrências "
            f"(referência gerada em {data}). As tools de ocorrência devolvem a província de "
            "cada registro (`province`), mas não filtram por ela: para um recorte, use "
            "`search_mineral_occurrences` por UF ou bbox; a URL deste documento é a "
            "consulta direta ao portal com essa província."
        )
    documento = {
        "id": entry.id,
        "title": entry.title,
        "text": texto,
        "url": entry.url,
        "metadata": {
            "kind": entry.kind,
            "name": entry.name,
            "occurrences": entry.occurrences,
            "reference_generated_at": ref["generated_at"],
        },
    }
    prov = reference_provenance(where)
    return documento, {"provenance": prov, "attribution": [prov["source_url"]]}


OCC_ID = re.compile(r"^occ:(\d{1,10})$")


def occurrence_document(detalhes: dict[str, Any]) -> dict[str, Any]:
    """Documento do contrato a partir da resposta de `get_occurrence_details`."""
    rotulos = (
        ("substance", "Substâncias"),
        ("economic_status", "Status econômico"),
        ("host_rocks", "Rochas hospedeiras"),
        ("enclosing_rocks", "Rochas encaixantes"),
        ("province", "Província"),
        ("utilitarian_class", "Classe utilitária"),
        ("uf", "UF"),
        ("municipality", "Município"),
        ("project", "Projeto"),
        ("sheet_code", "Código da folha"),
        ("sheet_name", "Folha"),
        ("positioning_method", "Método de geoposicionamento"),
    )
    linhas = [f"- **{r}:** {detalhes[k]}" for k, r in rotulos if detalhes.get(k)]
    coord = detalhes.get("coordinates")
    if coord:
        linhas.append(f"- **Coordenadas (WGS84):** lat {coord['lat']}, lon {coord['lon']}")
    titulo = f"Ocorrência mineral {detalhes['id']}"
    if detalhes.get("substance"):
        titulo += f" — {detalhes['substance']}"
    lugar = ", ".join(x for x in (detalhes.get("municipality"), detalhes.get("uf")) if x)
    if lugar:
        titulo += f" ({lugar})"
    metadata = {k: v for k, v in detalhes.items() if k not in ("provenance", "attribution")}
    return {
        "id": f"occ:{detalhes['id']}",
        "title": titulo,
        "text": f"# {titulo}\n\n" + "\n".join(linhas),
        "url": detalhes["provenance"]["source_url"],
        "metadata": metadata,
    }
