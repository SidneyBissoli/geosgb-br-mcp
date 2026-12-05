/**
 * Identidade e tunáveis do Worker de borda do geosgb-br-mcp — instância do modelo
 * `cloudflare-worker-container` do mcp-br-commons. Os demais módulos leem daqui.
 *
 * O servidor de verdade é Python e roda no contêiner; o que a borda precisa saber dele cabe aqui.
 * O que pode derivar do Python (versão, ferramentas, ícone) é conferido por
 * tests/test_worker_sync.py, na suíte do pytest da raiz.
 */

export const SERVER_CONFIG = {
  /** Nome curto do servidor (/status, landing, server card). Igual ao `serverInfo.name` do contêiner. */
  name: "geosgb",
  /**
   * Versão do servidor (/status, landing). O pacote é Python: a fonte é o pyproject.toml, e
   * tests/test_worker_sync.py reprova se esta divergir de `geosgb_mcp.__version__`.
   */
  version: "0.10.1",
  /** Título de exibição. Mesmo texto do `title` do server.json. */
  title: "GeoSGB — Serviço Geológico do Brasil",
  /** Uma frase: o que o servidor serve e de qual fonte. */
  description:
    "Servidor MCP das ocorrências minerais, afloramentos e unidades geológicas do Brasil, " +
    "a partir do GeoSGB, o geoportal do Serviço Geológico do Brasil (SGB/CPRM).",
  /** Contato exibido na landing page (a URL raiz é o que sysadmins da fonte veem no User-Agent). */
  contactEmail: "sbissoli76@gmail.com",
  /** Site do servidor: o DOMÍNIO PRÓPRIO, não o repositório (é o que o server.json declara). */
  websiteUrl: "https://geosgb.sidneybissoli.com",
  /** Repositório do código-fonte (server card, landing, JSON-LD). */
  repositoryUrl: "https://github.com/SidneyBissoli/geosgb-br-mcp",
  /** Chave do IndexNow. PÚBLICA por desenho (servida em `/<chave>.txt`): gerar uma por domínio. */
  indexNowKey: "60d5bc66ee109328249a92e4fb236edb",
  /** Rota do endpoint MCP — a mesma que o contêiner serve. */
  mcpRoute: "/mcp",
  /**
   * Hostnames aceitos no header Host do /mcp (spec MCP 2025-11-25: validar Host e Origin contra
   * DNS rebinding; 403 se inválido). O contêiner NÃO valida — este é o único lugar.
   */
  allowedHostnames: [
    "geosgb.sidneybissoli.com",
    "geosgb-br-mcp-edge.sidneybissoli.workers.dev",
    "localhost",
    "127.0.0.1",
  ] as readonly string[],
  /**
   * O /mcp exige credencial? `false` = aberto (nenhum `wrangler secret put API_KEY`). Vai para o
   * `authentication.required` do server card; tests/card.test.ts confere contra a borda.
   */
  authRequired: false,
  /**
   * Chave do `_meta` em que o contêiner pode mandar a classe do erro de uma tool (`contrato`,
   * `nao_encontrado`, `fonte`, `defeito`, `outro`); quando ausente, a borda classifica pela frase
   * (src/call-shape.ts). Namespace do servidor, para não colidir com outro.
   */
  errorClassMetaKey: "com.sidneybissoli.geosgb/classe-do-erro",
} as const;

/** Instância do contêiner. UMA por desenho (`max_instances: 1` no wrangler.jsonc). */
export const CONTAINER_INSTANCE = "geosgb-1";

/** Tempo sem requisições até o contêiner dormir (formato do @cloudflare/containers: "10m", "1h"). */
export const CONTAINER_SLEEP_AFTER = "15m";

/** Tempo máximo da sonda do /healthz do contêiner em GET /health (ms). */
export const HEALTH_PROBE_TIMEOUT_MS = 3_000;

/**
 * As ferramentas do servidor — nome e título. Alimentam a landing e o server card quando o
 * contêiner não responde. Manter em dia com o servidor por teste no repositório da instância
 * (o sih compara com ../src/tools.ts; o geosgb, com o `tools/list` do Python).
 */
export const TOOLS = [
  { name: "search_mineral_occurrences", title: "Buscar ocorrências minerais" },
  { name: "search_rare_earth_occurrences", title: "Buscar ocorrências de terras raras" },
  { name: "get_occurrence_details", title: "Detalhar ocorrência mineral" },
  { name: "list_mineral_substances", title: "Listar substâncias minerais" },
  { name: "get_geological_outcrops", title: "Listar afloramentos geológicos" },
  { name: "get_lithology_by_area", title: "Unidades geológicas por área ou ponto" },
  { name: "search", title: "Search the GeoSGB catalog" },
  { name: "fetch", title: "Fetch a GeoSGB document" },
] as const satisfies readonly { name: string; title: string }[];

/**
 * Páginas de conteúdo próprias servidas na raiz do domínio além da landing (ex.: a comparação do
 * sih com microdatasus e PySUS). Entram no sitemap. `html` é a página inteira.
 */
export const EXTRA_PAGES: readonly { route: string; lastmod: string; html: () => string }[] = [];

/**
 * Rate limit de entrada por cliente (IP). Token bucket em memória por isolate: proteção contra
 * burst, não limite global. 20/5 por segundo: abaixo disso o mcpscore (~60 requisições de protocolo
 * em segundos) leva 429 (medido no sih em 25/09/2026).
 */
export const RATE_LIMIT = {
  clientBurst: 20,
  clientRefillPerSec: 5,
  maxClientBuckets: 1000,
} as const;

/** Texto da LANDING PAGE — a única superfície própria do produto. `lang` segue o PÚBLICO. */
export const LANDING = {
  lang: "pt-BR" as "pt-BR" | "en",
  resumo:
    "Servidor MCP das ocorrências minerais, afloramentos geológicos e unidades litoestratigráficas " +
    "do Brasil, a partir do GeoSGB (Serviço Geológico do Brasil), com a fonte citada em cada resposta.",
  exemplos: [
    "“Onde há ocorrências de lítio em Minas Gerais?”",
    "“Quais ocorrências de terras raras o SGB registra na Bahia?”",
    "“Em que unidade geológica fica o centro de Ouro Preto?”",
    "“Quais afloramentos descritos há no município de Itabira?”",
  ] as readonly string[],
  destaques: [
    "36 mil ocorrências minerais da camada oficial do SGB, com substâncias, status econômico, província e coordenadas.",
    "Busca por substância, UF, município ou retângulo de coordenadas; terras raras com ferramenta própria.",
    "Afloramentos e unidades litoestratigráficas por área ou ponto.",
    "Toda resposta cita a camada consultada e o instante da consulta ao portal do SGB.",
  ] as readonly string[],
  repoUrl: SERVER_CONFIG.repositoryUrl,
  /** Pacote instalável localmente (npm, PyPI), ou "" se não houver. */
  packageUrl: "https://pypi.org/project/geosgb-mcp/",
  /** Onde o pacote mora, para o rótulo do link ("npm", "PyPI"). */
  packageRegistry: "PyPI" as "npm" | "PyPI",
  docsUrl: "",
  emOutroIdioma: {
    lang: "en" as "pt-BR" | "en",
    resumo:
      "Brazil's mineral occurrences, geological outcrops and lithostratigraphic units for your AI " +
      "assistant, from GeoSGB, the Geological Survey of Brazil's geoportal — every record with its source.",
    exemplos: [
      "“Where are the lithium occurrences in Minas Gerais?”",
      "“Which rare earth occurrences does the Geological Survey of Brazil record in Bahia?”",
    ] as readonly string[],
  },
} as const;
