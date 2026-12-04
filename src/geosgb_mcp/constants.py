"""Constantes e configurações do GeoSGB MCP."""

from dataclasses import dataclass
from typing import Literal, get_args

# URLs base
BASE_URL = "https://geoportal.sgb.gov.br/server/rest/services"

# Endpoints disponíveis — fonte única da verdade (client.py importa daqui).
# Contrato vivo: tests/test_endpoints_contract.py valida cada caminho contra
# o geoportal real (cron semanal em .github/workflows/integration.yml).
ENDPOINTS = {
    "ocorrencias": "/geologia/ocorrencias/MapServer/0",
    "afloramentos": "/geologia/afloramentos/MapServer/0",
    # 2026-08: o SGB removeu a extensão FeatureServer deste serviço (erro 500
    # "extension 'featureserver' not found"); migrado para o MapServer homônimo.
    # ATENÇÃO: aponta para a RAIZ do serviço porque há uma camada POR ESTADO
    # com ids instáveis (buracos na sequência; estados novos ganham ids novos —
    # ex.: Acre 2026 = 29). Quem consumir deve resolver a camada dinamicamente
    # via ?f=json (lista `layers`) e só então chamar /<id>/query — client.query()
    # NÃO funciona direto nesta chave.
    "litoestratigrafia_estados": "/geologia/litoestratigrafia_estados/MapServer",
    "litoestratigrafia_1m": "/geologia/litoestratigrafia_1000000/MapServer/0",
    # `sedimento_corrente` SAIU em 2026-09-17 (Sessão 3, decisão por camada).
    # Histórico: /sedimento_corrente_query_all morreu na fonte em 2026-08 e a
    # chave migrou para /geoquimica/geoquimica_integrada/MapServer/2
    # ("Sedimento de Corrente", 151.473 pontos). Medida ao vivo em
    # 2026-09-17, a camada NÃO tem resultado analítico: os 52 campos são
    # metadados de amostragem (PROJETO, CLASSE, NUM_CAMPO, NUM_LAB, PH,
    # EH_MILIVOL, VOLUME_L, descrição do local) e um URL para o documento no
    # RIGeo — nenhum campo de elemento químico, em nenhuma das 9 camadas de
    # geoquimica_integrada nem em geoquimica_integrada_all (sem tabelas nem
    # relationships). Não tem UF, não pagina ("Pagination is not supported")
    # e corta em 1.000 (maxRecordCount). Tool por elemento não é construível
    # sobre essa fonte; vigiar camada que ninguém serve é custo sem retorno.
}


@dataclass(frozen=True)
class Layer:
    """O que a proveniência precisa saber de uma camada SERVIDA por tool.

    `path` é o mesmo caminho de ENDPOINTS (o contrato semanal vigia por lá);
    `name` é o `name` da camada e `copyright_text` o `copyrightText` do
    SERVIÇO (raiz do MapServer) — no nível da camada ele vem vazio nas quatro
    camadas vigiadas (lido em 2026-09-17) e o texto muda de serviço para
    serviço, por isso não se copia de ocorrências. `verified_at` é o dia em
    que esses valores foram lidos do `?f=pjson`.
    """

    path: str
    name: str
    copyright_text: str
    verified_at: str


# Registro das camadas que TÊM tool — só essas entram aqui; ENDPOINTS lista
# também as vigiadas e não servidas. É deste registro que `provenance.py`
# deriva o endpoint, o `dataset`, a licença (o copyrightText) e a citação:
# até 2026-09-17 (Sessão 3, pré-requisito) tudo isso era constante fixa de
# ocorrências, e a primeira tool sobre outra camada citaria a camada errada.
#
# Medido em 2026-09-17 nas camadas que a Sessão 3 decidiu servir (o valor
# vai aqui, não se deduz): `afloramentos` — camada "Afloramentos
# geológicos", serviço com copyrightText "Serviço Geológico do Brasil -
# CPRM", maxRecordCount 300.000 (abaixo dos 360.042 pontos: consulta sem
# filtro CORTA), 21 campos — servida por `get_geological_outcrops` desde
# 0.6.0; `litoestratigrafia_1m` — "Unidades litoestratigráficas -
# 1:1.000.000 [2004]", copyright "Serviço Geológico do Brasil - CPRM",
# maxRecordCount 100.000 (46.712 polígonos: nada corta), 30 campos,
# polígonos — servida por `get_lithology_by_area` desde 0.7.0. Só
# ocorrências traz "SGB" no copyright. (`sedimento_corrente`, copyright
# "Serviço Geológico do Brasil - CPRM", maxRecordCount 1.000, saiu — ver
# ENDPOINTS.)
LAYERS: dict[str, Layer] = {
    "ocorrencias": Layer(
        path=ENDPOINTS["ocorrencias"],
        name="Ocorrências minerais",
        copyright_text="Serviço Geológico do Brasil - SGB - CPRM",
        # Serviço geologia/ocorrencias/MapServer, currentVersion 11.3,
        # maxRecordCount 100.000 (a camada tem 36.484: nenhuma WHERE corta).
        verified_at="2026-09-17",
    ),
    "afloramentos": Layer(
        path=ENDPOINTS["afloramentos"],
        name="Afloramentos geológicos",
        copyright_text="Serviço Geológico do Brasil - CPRM",
        # Serviço geologia/afloramentos/MapServer, currentVersion 11.3,
        # maxRecordCount 300.000 para 360.042 pontos: só a consulta SEM
        # filtro corta (`exceededTransferLimit`), e a tool não a permite.
        verified_at="2026-09-17",
    ),
    "litoestratigrafia_1m": Layer(
        path=ENDPOINTS["litoestratigrafia_1m"],
        name="Unidades litoestratigráficas - 1:1.000.000 [2004]",
        copyright_text="Serviço Geológico do Brasil - CPRM",
        # Serviço geologia/litoestratigrafia_1000000/MapServer, currentVersion
        # 11.3, polígonos, maxRecordCount 100.000 para 46.712 polígonos:
        # nenhum recorte corta. SR do serviço 102100, `sourceSpatialReference`
        # 4326 — `SHAPE.AREA` está em graus quadrados.
        verified_at="2026-09-17",
    ),
}

# Configurações de requisição. DEFAULT_TIMEOUT é o que o cliente usa de fato
# (client.py lê daqui); até 2026-09-17 valia 30 aqui e 60 fixo no cliente, e
# ninguém lia o 30. O valor é o que vinha valendo: uma busca larga (UF inteira,
# 7,8 MB) leva ~11 s e a lista de substâncias ~18 s — 30 seria curto.
DEFAULT_TIMEOUT = 60.0
DEFAULT_LIMIT = 100
# Teto do `limit` pelo que CHEGA ao cliente (~80 mil caracteres: o Claude Code
# corta a saída de MCP aí), não pelo que a fonte devolve. Medido na sonda das
# quatro camadas (2026-12-04): com o teto antigo de 1000, uma página saía com
# 341 mil caracteres (terras raras), 351 mil (ouro em MG) e 441 mil
# (afloramentos de Santa Bárbara/MG) — o fim da lista nunca chegava. Por item:
# ~350 caracteres por ocorrência, ~440 por afloramento (toponímia longa, até
# ~620), ~645 por unidade geológica. 120 pontos e 100 unidades cabem com folga;
# o portão de tamanho (tests/test_tamanho.py) mede o pior caso ao vivo.
MAX_LIMIT = 120
LITHOLOGY_MAX_LIMIT = 100

# Campos que as buscas pedem à fonte (`outFields`) — só os que a resposta
# usa. Até 2026-09-17 as duas buscas pediam `*` (37 campos) e a resposta
# aproveitava 8: `UF = 'MG'` (7.562 registros) vinha em 8,0 MB / 10,6 s com
# `*` + geometria e em 2,2 MB / 3,8 s com estes 8 + geometria (medido em
# 2026-09-17; a geometria pesa pouco, os 29 campos sobrando é que pesavam).
# A camada NÃO tem `TIPOLOGIA` (lista real de 37 campos lida em 2026-09-17):
# pedi-lo dá 400 "Failed to execute query", e o campo `typology` que as tools
# devolviam era sempre nulo — saiu do contrato. `get_occurrence_details`
# segue com `*`: é um registro.
OCCURRENCE_FIELDS = (
    "ID_OCORRENCIA",
    "SUBSTANCIAS",
    "STATUS_ECONOMICO",
    "ROCHAS_HOSPEDEIRAS",
    "PROVINCIA",
    "UF",
    "MUNICIPIO",
    "PROJETO",
)
# A busca de ETR não devolve `project`.
RARE_EARTH_FIELDS = tuple(f for f in OCCURRENCE_FIELDS if f != "PROJETO")

# Campos que `get_geological_outcrops` pede à camada de afloramentos (21
# campos na fonte). Medido em 2026-09-17 em Santa Bárbara/MG (1.333 pontos):
# estes 8 + coordenadas vêm em 0,50 MB / 0,2 s; `ROCHAS` custa +0,03 MB;
# `DESCRICAO` sozinha quase dobra a resposta (0,89 MB / 2,7 s) e fica FORA.
# `DATA_CADASTRO` chega em milissegundos de epoch (a tool converte para
# data ISO); `TIPO_AFLORAMENTO` é nulo em 127.008 registros (35%). Os outros
# campos da camada (OBJECTID, ORIGEM, METODO_GEOPOSICIONAMENTO, GEOLOGO,
# NUMERO_CAMPO, SUREG, CODIGO_FOLHA, FOLHA, X, Y, DATUM) não entram.
OUTCROP_FIELDS = (
    "ID_AFLORAMENTO",
    "TOPONIMIA",
    "TIPO_AFLORAMENTO",
    "ROCHAS",
    "MUNICIPIO",
    "UF",
    "PROJETO",
    "DATA_CADASTRO",
)

# Teto da área do bbox de `get_geological_outcrops`, em graus quadrados
# (WGS84). A camada tem 360.042 pontos, a fonte não pagina e só corta sem
# filtro nenhum (300.000): o teto é o que segura a resposta. Medido em
# 2026-09-17 na região mais densa (Quadrilátero Ferrífero, MG): 1°×1° =
# 8.572 pontos / 3,0 MB / 2,4 s; 2°×2° = 22.042 / 7,9 MB / 4,9 s; 3°×3° =
# 32.177 / 11 MB / 8,9 s; 10°×10° = 122.998 / 40 MB / 41 s (httpx direto;
# pela tool ponta a ponta o 1°×1° levou ~3,5 s). Um grau quadrado é o maior
# recorte que fica abaixo de 10 mil pontos e de 5 MB no pior caso.
OUTCROP_BBOX_MAX_DEG2 = 1.0

# Campos que `get_lithology_by_area` pede à camada de litoestratigrafia
# 1:1.000.000 (30 campos na fonte, 46.712 polígonos). SEM geometria sempre:
# com ela o 1°×1° vira 6,4 MB (35×). Medido em 2026-09-17 num 1°×1° sobre o
# Quadrilátero Ferrífero (311 polígonos, 60 unidades): estes 17 campos vêm
# em 0,15 MB / 0,4 s; `LEGENDA` (texto de 2.000) subiria para 0,24 MB e `*`
# para 0,34 MB — ficam fora, e na agregação por unidade não haveria "a"
# legenda mesmo. `SHAPE.AREA` (nome com ponto) responde 200 em `outFields`
# explícito; é a área do polígono INTEIRO em graus quadrados (fonte em
# WGS84), não a parte dentro do recorte. Nulos no mesmo recorte: SIGLA_PAI e
# NOME_PAI em 104 de 311, SISTEMA_MIN/EPOCA_MIN em 99, SISTEMA_MAX/EPOCA_MAX
# em 171 — todos anuláveis. Os outros campos (OBJECTID, ID_UNIDADE_
# ESTRATIGRAFICA, AMBIENTE_TECTONICO, SUB_AMBIENTE_TECTONICO, LEGENDA,
# ESCALA, MAPA, RANGE, SIGLAS_HISTORICAS, GRUPO, SHAPE.LEN, RECORD_HASH)
# não entram.
LITHOLOGY_FIELDS = (
    "SIGLA",
    "HIERARQUIA",
    "NOME",
    "SIGLA_PAI",
    "NOME_PAI",
    "LITOTIPOS",
    "IDADE_MIN",
    "IDADE_MAX",
    "EON_MIN",
    "EON_MAX",
    "ERA_MIN",
    "ERA_MAX",
    "SISTEMA_MIN",
    "SISTEMA_MAX",
    "EPOCA_MIN",
    "EPOCA_MAX",
    "SHAPE.AREA",
)

# Teto da área do bbox de `get_lithology_by_area`, em graus quadrados
# (WGS84). A camada não corta (maxRecordCount 100.000 para 46.712
# polígonos) e a agregação por unidade é no cliente (`groupBy SIGLA` com
# bbox responde certo, mas em 140 s; `returnDistinctValues` com bbox dá
# 400): o teto é o que segura a resposta. Medido em 2026-09-17, sem
# geometria, 17 campos (httpx direto): 1°×1° = 311 polígonos / 60 unidades
# / 0,15 MB / 0,4 s; 5°×5° = 4.614 / 293 / 2,2 MB / 3,4 s; 10°×10° =
# 13.880 / 7,9 MB / 4,7 s. Vinte e cinco graus quadrados ficam abaixo de
# 5 mil polígonos e de 3 MB.
LITHOLOGY_BBOX_MAX_DEG2 = 25.0

# Validade do cache em processo de `list_mineral_substances`, em segundos.
# A lista nasce de baixar a camada inteira (36.484 registros só com
# SUBSTANCIAS: 1,6 MB / ~20 s em 2026-09-17) porque a fonte recusa agregar
# esse campo: `outStatistics` + `groupByFieldsForStatistics=SUBSTANCIAS`
# responde 400 "Unable to complete operation" mesmo com `UF = 'AC'`, e
# `returnDistinctValues` também 400 — o mesmo groupBy por `UF` ou
# `STATUS_ECONOMICO` responde 200 em 0,1 s; é o campo multivalor ("Ouro,
# Prata", texto 255) que o servidor não agrupa. A lista muda raramente
# (cadastro do SGB, sem `lastEditDate` no serviço); um dia de validade
# amortiza os 20 s em uma ida por processo por dia.
SUBSTANCES_CACHE_TTL = 24 * 60 * 60

# Termos de busca para ETRs — a ÚNICA lista que search_rare_earth_occurrences
# usa (`SUBSTANCIAS LIKE '%termo%'`, um OR por termo). Até 2026-09-17 a tool
# tinha uma lista própria de 5 termos "para evitar queries muito longas", sem
# medição; e os elementos aqui estavam sem acento, que o LIKE da fonte não
# perdoa (sensível a caixa e acento: "Cério" casa 25, "Cerio" zero).
#
# Medido contra o portal em 2026-09-17 (36.484 registros), achados por termo:
# "Terras raras" 44, "Cério" 25, "Lantânio" 24, "Ítrio" 4, "Neodímio" 1; os
# demais zero na fonte de hoje (ficam: são grafias legítimas que o cadastro
# pode passar a usar e custam só comprimento de WHERE). A WHERE completa
# (13 termos + 6 rochas, 703 caracteres) responde: count 1,7 s, query 5,5 s,
# 2.383 registros — contra 1,1 s / 4,7 s / 2.352 da lista curta de 5 + 2.
REE_SEARCH_TERMS = [
    "Terras raras",
    "Elementos terras raras",
    "ETR",
    "Monazita",
    "Bastnasita",
    "Xenotima",
    "Cério",
    "Lantânio",
    "Neodímio",
    "Ítrio",
    "Samário",
    "Európio",
    "Gadolínio",
]

# Rochas hospedeiras típicas de ETRs (`ROCHAS_HOSPEDEIRAS LIKE`), entram com
# include_related_rocks=True. Achados por rocha em 2026-09-17: "Pegmatito"
# 2.291, "Carbonatito" 20, "Nefelina sienito" 4, "Granito alcalino" 1,
# "Sienito alcalino" e "Fonolito" zero. "Pegmatito" sozinho é 96% do
# resultado com as rochas (2.383 registros, 2,7 MB, 5,5 s, contra 74
# registros, 60 KB, 1,5 s só por substância) — por isso, desde 2026-09-17
# (Sessão 2), o default da tool é include_related_rocks=False: a busca por
# rochas é opt-in e a descrição da tool diz o que cada modo traz.
REE_HOST_ROCKS = [
    "Carbonatito",
    "Nefelina sienito",
    "Sienito alcalino",
    "Granito alcalino",
    "Pegmatito",
    "Fonolito",
]

# Siglas das 27 unidades da federação, como a coluna UF da fonte as grava
# (maiúsculas). O tipo é o que as tools usam no parâmetro `uf`: o SDK publica
# as siglas como `enum` no inputSchema e recusa qualquer outra coisa com a
# lista na mensagem. Até 2026-09-17 UF_CODES existia e ninguém lia:
# `uf="Minas"` virava `UF = 'MINAS'` e devolvia zero como se fosse resposta.
# `Literal[tuple(...)]` não serve (o SDK não enxerga os membros), por isso o
# Literal é explícito e a lista deriva dele — uma fonte só.
UF = Literal[
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]
UF_CODES: tuple[str, ...] = get_args(UF)
