"""Modelos Pydantic do contrato de saída das tools (o que o cliente MCP recebe).

Anotar o retorno da tool com um destes faz o SDK publicar `outputSchema` em
tools/list, preencher `structuredContent` em tools/call e VALIDAR a resposta
em runtime (resposta desobediente vira `isError`). Os nomes são os em inglês
que as tools já devolviam antes de existir contrato.

Regra: todo campo é obrigatório e anulável, sem default. O SDK serializa o
`structuredContent` a partir do modelo (`model_dump`) e o texto a partir do
dict cru: um default preencheria só o estruturado e os dois divergiriam —
tests/test_output_contract.py exige que sejam iguais, e tests/test_models.py
prende a regra nos próprios modelos.

Até 2026-09-17 este módulo também trazia modelos da FONTE (aliases ArcGIS em
português: `MineralOccurrence`, `GeologicalOutcrop`, `SearchResult`), que
nenhuma tool usava — as tools montam os dicts direto de `attributes`. Foram
removidos: modelo que só o teste dele usa é contrato com ninguém.
"""

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# Descrições dos campos de TOPO de cada resposta (desde 0.8.0): é o que o
# `outputSchema` publica ao cliente e o que a regra
# `tools_output_properties_documented` do mcpscore mede (ela desce por
# `properties`, não por `$ref`/`anyOf`/`items`). `Field(description=...)` sem
# default mantém o campo obrigatório — a regra do cabeçalho segue valendo.


def D_PROVENANCE() -> Any:
    return Field(
        description="Bloco de proveniência (contrato v1.0 do portfólio): fonte, camada, "
        "WHERE efetiva, URL que reproduz a consulta, instante da extração em UTC e licença"
    )


def D_ATTRIBUTION() -> Any:
    return Field(description="URLs de origem distintas desta resposta (a lista de atribuição a citar)")


def D_COUNT() -> Any:
    return Field(description="Quantos itens esta resposta traz (depois de limit/offset)")


def D_OFFSET() -> Any:
    return Field(description="Quantos itens foram pulados antes desta página (o offset pedido)")


# --- Proveniência (contrato v1.0 do portfólio; montado em provenance.py) ---
# Desde 2026-09-17 (0.4.0) todo modelo de saída carrega `provenance` e
# `attribution`, obrigatórios como os demais campos. As chaves seguem a
# ordem canônica do contrato; ausência é null explícito.


class ProvenanceSource(BaseModel):
    name: str
    agency: Optional[str]
    database: Optional[str]
    endpoint: Optional[str]


class ProvenanceDataset(BaseModel):
    id: Optional[str]
    version: Optional[str]
    name: Optional[str]


class ProvenanceLicense(BaseModel):
    """Piso legal do contrato: ao menos `id` ou `name` (prende-se no gate)."""

    id: Optional[str]
    name: Optional[str]
    url: Optional[str]
    terms_url: Optional[str]
    verified_at: Optional[str]


class ProvenanceFieldSource(BaseModel):
    fields: list[str]
    source_url: str
    dataset_id: Optional[str]
    data_vintage: Optional[str]
    retrieved_at: Optional[str]


class RetrievalAnomaly(BaseModel):
    kind: Literal["timeout", "network", "http_4xx", "http_5xx", "rate_limited", "malformed_body"]
    count: int = Field(ge=1)


class Retrieval(BaseModel):
    """Diagnóstico de origem da chamada (contrato v1.1): medição real; null = não medido."""

    requests: int = Field(ge=1, description="Idas distintas à origem que compõem esta resposta")
    attempts: int = Field(ge=1, description="Tentativas somadas, incluindo as repetidas (>= requests)")
    anomalies: list[RetrievalAnomaly] = Field(
        description="Anomalias superadas até o sucesso, somadas por classe, em ordem fixa; [] se nenhuma"
    )
    unstable: bool = Field(
        description="true se houve repetição ou anomalia: trate o dado como obtido com dificuldade"
    )


class Provenance(BaseModel):
    """Bloco canônico: de onde o dado veio, com que recorte, quando e sob que regime."""

    contract_version: str
    source: ProvenanceSource
    dataset: ProvenanceDataset
    dimension_key: Optional[dict[str, str]]
    data_vintage: Optional[str]
    retrieved_at: str
    source_url: str
    api_version: Optional[str]
    license: ProvenanceLicense
    citation: str
    notices: list[str]
    derived: bool
    derivation_note: Optional[str]
    served_from_cache: Optional[bool]
    retrieval: Optional[Retrieval]
    field_sources: Optional[list[ProvenanceFieldSource]]


class Coordinates(BaseModel):
    """Coordenadas geográficas em WGS84."""

    lat: float
    lon: float


class OccurrenceSummary(BaseModel):
    """Uma ocorrência na lista de `search_mineral_occurrences`."""

    id: int
    substance: Optional[str]
    economic_status: Optional[str]
    host_rocks: Optional[str]
    # Até 2026-09-17 havia `typology` aqui: a camada não tem o campo
    # TIPOLOGIA (37 campos lidos na fonte), saía sempre nulo.
    province: Optional[str]
    uf: Optional[str]
    municipality: Optional[str]
    project: Optional[str]
    coordinates: Optional[Coordinates]


class OccurrenceSearchResult(BaseModel):
    """Resposta de `search_mineral_occurrences`."""

    count: int = D_COUNT()
    total_count: int = Field(description="Total de ocorrências que atendem ao filtro na fonte")
    offset: int = D_OFFSET()
    features: list[OccurrenceSummary] = Field(
        description="Ocorrências minerais desta página: id, substâncias, status econômico, "
        "rochas hospedeiras, província, UF, município, projeto e coordenadas"
    )
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


class RareEarthOccurrence(BaseModel):
    """Uma ocorrência na lista de `search_rare_earth_occurrences`."""

    id: int
    substance: Optional[str]
    economic_status: Optional[str]
    host_rocks: Optional[str]
    province: Optional[str]
    uf: Optional[str]
    municipality: Optional[str]
    coordinates: Optional[Coordinates]


class RareEarthSearchResult(BaseModel):
    """Resposta de `search_rare_earth_occurrences`."""

    count: int = D_COUNT()
    total_count: int = Field(description="Total de ocorrências de terras raras que atendem ao filtro na fonte")
    offset: int = D_OFFSET()
    features: list[RareEarthOccurrence] = Field(
        description="Ocorrências de terras raras: id, substâncias, status econômico, rochas "
        "hospedeiras, província, UF, município e coordenadas"
    )
    search_terms_used: list[str] = Field(
        description="Termos de substância (e, com include_related_rocks, de rocha hospedeira) "
        "que entraram na consulta"
    )
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


class OccurrenceDetails(BaseModel):
    """Resposta de `get_occurrence_details`."""

    id: int = Field(description="Identificador da ocorrência na fonte (ID_OCORRENCIA)")
    substance: Optional[str] = Field(description="Substâncias, separadas por vírgula, como a fonte grava")
    economic_status: Optional[str] = Field(
        description="Status econômico: Mina, Garimpo, Indeterminado ou Não explotado"
    )
    host_rocks: Optional[str] = Field(description="Rochas hospedeiras da mineralização")
    enclosing_rocks: Optional[str] = Field(description="Rochas encaixantes")
    province: Optional[str] = Field(description="Província mineral (campo PROVINCIA)")
    utilitarian_class: Optional[str] = Field(description="Classes utilitárias da substância")
    uf: Optional[str] = Field(description="Sigla da unidade da federação")
    municipality: Optional[str] = Field(description="Município, com a grafia da fonte")
    project: Optional[str] = Field(description="Projeto de mapeamento que cadastrou a ocorrência")
    sheet_code: Optional[str] = Field(description="Código da folha cartográfica")
    sheet_name: Optional[str] = Field(description="Nome da folha cartográfica")
    positioning_method: Optional[str] = Field(description="Método de geoposicionamento do ponto")
    coordinates: Optional[Coordinates] = Field(description="Coordenadas do ponto em graus WGS84, ou nulo")
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


class SubstanceList(BaseModel):
    """Resposta de `list_mineral_substances`."""

    count: int = Field(description="Quantas substâncias distintas a camada cadastra")
    substances: list[str] = Field(
        description="Nomes de substância exatamente como a fonte os grava, em ordem alfabética"
    )
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


class OutcropSummary(BaseModel):
    """Um afloramento na lista de `get_geological_outcrops`.

    Campos da camada "Afloramentos geológicos" (constants.OUTCROP_FIELDS).
    `outcrop_type` é nulo em cerca de 35% da fonte;
    `registered_at` é a data ISO (`YYYY-MM-DD`) convertida do epoch em
    milissegundos que a fonte grava em `DATA_CADASTRO`, ou nulo.
    """

    id: int
    toponymy: Optional[str]
    outcrop_type: Optional[str]
    rocks: Optional[str]
    uf: Optional[str]
    municipality: Optional[str]
    project: Optional[str]
    registered_at: Optional[str]
    coordinates: Optional[Coordinates]


class OutcropSearchResult(BaseModel):
    """Resposta de `get_geological_outcrops`."""

    count: int = D_COUNT()
    total_count: int = Field(description="Total de afloramentos que atendem ao filtro na fonte")
    offset: int = D_OFFSET()
    features: list[OutcropSummary] = Field(
        description="Afloramentos desta página: id, toponímia, tipo, rochas, UF, município, "
        "projeto, data de cadastro e coordenadas"
    )
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


class LithologyUnit(BaseModel):
    """Uma unidade litoestratigráfica em `get_lithology_by_area`.

    NÃO é um registro da fonte: é a agregação, no cliente, dos polígonos da
    camada "Unidades litoestratigráficas - 1:1.000.000 [2004]" que têm a
    mesma `SIGLA` (`code`) e intersectam o recorte (constants.LITHOLOGY_FIELDS).
    Os atributos descritivos vêm do primeiro polígono da unidade lido (são
    iguais entre polígonos da mesma sigla na fonte). `polygon_count` é
    quantos polígonos entraram; `area_deg2` é a soma de `SHAPE.AREA` desses
    polígonos INTEIROS, em graus quadrados (a fonte é WGS84), não a parte
    deles dentro do recorte — nulo quando nenhum trouxe área. `code` é nulo
    quando a fonte devolve `SIGLA` nula: esses polígonos agregam numa
    unidade sem sigla em vez de sumir, para `polygon_count` somar o total.
    Idades em milhões de anos (Ma); `system_*`/`epoch_*` são nulos em um
    terço a metade dos polígonos.
    """

    code: Optional[str]
    name: Optional[str]
    hierarchy: Optional[str]
    parent_code: Optional[str]
    parent_name: Optional[str]
    lithotypes: Optional[str]
    age_min_ma: Optional[float]
    age_max_ma: Optional[float]
    eon_min: Optional[str]
    eon_max: Optional[str]
    era_min: Optional[str]
    era_max: Optional[str]
    system_min: Optional[str]
    system_max: Optional[str]
    epoch_min: Optional[str]
    epoch_max: Optional[str]
    polygon_count: int
    area_deg2: Optional[float]


class LithologySearchResult(BaseModel):
    """Resposta de `get_lithology_by_area`.

    `count`/`total_count`/`offset` contam UNIDADES (o que a lista traz);
    `polygon_count` é o total de polígonos lidos da fonte antes da agregação
    (a soma dos `polygon_count` das unidades, antes do corte de `limit`).
    `provenance.derived` é True: a resposta é derivada, não a fonte crua.
    """

    count: int = Field(description="Quantas unidades esta resposta traz (depois de limit/offset)")
    total_count: int = Field(description="Total de unidades distintas (por sigla) que intersectam o recorte")
    offset: int = Field(description="Quantas unidades foram puladas antes desta página (o offset pedido)")
    polygon_count: int = Field(
        description="Total de polígonos lidos da fonte antes da agregação por unidade"
    )
    units: list[LithologyUnit] = Field(
        description="Unidades litoestratigráficas, da maior area_deg2 para a menor (agregadas "
        "no cliente por sigla; sem geometria)"
    )
    provenance: Provenance = D_PROVENANCE()
    # Lista canônica de `source_url` distintas (RFC attribution do MCP).
    attribution: list[str] = D_ATTRIBUTION()


# --- Contrato Deep Research (`search` e `fetch`, desde 0.8.0) ---
# Os campos do contrato da OpenAI, com as descrições pt-BR do
# `@sbissoli/mcp-search` (contract.ts), mais `provenance`/`attribution` do
# portfólio ao lado — chave extra não atrapalha o Deep Research.


class SearchHit(BaseModel):
    """Um documento achado por `search`."""

    id: str = Field(min_length=1, description="Identificador único do documento no servidor; é o que `fetch` recebe")
    title: str = Field(description="Título legível do documento")
    url: str = Field(description="URL pública canônica do documento — a citação do ChatGPT depende dela")


class SearchOutput(BaseModel):
    """Resposta de `search`."""

    results: list[SearchHit] = Field(description="Documentos encontrados, em ordem de relevância")
    provenance: Provenance = D_PROVENANCE()
    attribution: list[str] = D_ATTRIBUTION()


class FetchDocument(BaseModel):
    """Resposta de `fetch`."""

    id: str = Field(min_length=1, description="Identificador único do documento no servidor; é o que `fetch` recebe")
    title: str = Field(description="Título legível do documento")
    text: str = Field(description="Conteúdo integral do documento, legível (Markdown)")
    url: str = Field(description="URL pública canônica do documento — a citação do ChatGPT depende dela")
    metadata: Optional[dict[str, Any]] = Field(
        description="Pares chave/valor adicionais sobre o documento (tipo, fonte, período…)"
    )
    provenance: Provenance = D_PROVENANCE()
    attribution: list[str] = D_ATTRIBUTION()
