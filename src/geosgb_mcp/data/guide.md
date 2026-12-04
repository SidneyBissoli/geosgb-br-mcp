# Guia do geosgb-br-mcp

Dados geológicos do Brasil a partir do GeoSGB, o geoportal do Serviço Geológico
do Brasil (SGB/CPRM), servidos por um conector MCP somente leitura. Este guia é
offline: lê-lo não vai à fonte.

## As três camadas servidas

| Camada | Tamanho | Tools |
|---|---|---|
| Ocorrências minerais | 36.484 registros, 37 campos | `search_mineral_occurrences`, `search_rare_earth_occurrences`, `get_occurrence_details`, `list_mineral_substances` |
| Afloramentos geológicos | 360.042 pontos em 3.540 municípios | `get_geological_outcrops` |
| Unidades litoestratigráficas - 1:1.000.000 [2004] | 46.712 polígonos | `get_lithology_by_area` |

A camada de sedimento de corrente (151.473 pontos) é vigiada pelo contrato
semanal mas não é servida: não publica resultados analíticos — este servidor não
responde geoquímica.

## Fluxo das tools

1. **Que substância?** `list_mineral_substances` devolve os nomes exatamente como
   a fonte os grava. A resource `geosgb://reference/substances` traz a mesma
   lista (185 substâncias), com o número de ocorrências de cada uma, sem ir à
   fonte.
2. **Onde ocorre?** `search_mineral_occurrences` filtra por substância, UF,
   município, status econômico e/ou retângulo (bbox). Para terras raras há a
   busca pronta `search_rare_earth_occurrences`.
3. **O registro inteiro:** `get_occurrence_details` pelo `id` de uma ocorrência.
4. **Rocha em campo, não minério:** `get_geological_outcrops` (afloramentos).
5. **Que unidade geológica há aqui?** `get_lithology_by_area`, por bbox ou ponto.
6. **ChatGPT Deep Research:** `search` acha substâncias e províncias minerais na
   referência offline; `fetch` lê uma delas (`subst:<nome>`, `prov:<nome>`) ou
   uma ocorrência viva pelo id (`occ:<ID>`).

## O que cada filtro aceita

- **`uf`**: a sigla em maiúsculas, uma das 27 (`"MG"`, não `"mg"` nem
  `"Minas"`). O esquema publica a lista e recusa qualquer outra coisa.
- **`substance`** (ocorrências): casa por `LIKE`, **sensível a caixa e acento**.
  "Nióbio" casa 564 registros; sem acento, zero. "Cério" casa 25; sem acento,
  zero. Use a grafia da fonte: "Ouro", "Lítio", "Nióbio", "Terras raras".
- **`municipality`**: em ocorrências, `LIKE` sensível a caixa e acento; em
  afloramentos, **igualdade exata** ("Santa Bárbara" acha 1.333 pontos; sem
  acento, zero).
- **`economic_status`**: exatamente "Mina", "Garimpo", "Indeterminado" ou
  "Não explotado" (14.906 Indeterminado, 9.089 Não explotado, 7.479 Mina,
  5.010 Garimpo). Não existe "Ocorrência".
- **bbox** (`bbox_xmin`, `bbox_ymin`, `bbox_xmax`, `bbox_ymax`): graus WGS84,
  os quatro cantos juntos ou nenhum; incompleto, invertido ou fora do globo é
  recusado antes de ir à fonte. Teto de 1 grau quadrado em afloramentos e de
  25 em litoestratigrafia.
- **ponto** (`lon`, `lat`, só em `get_lithology_by_area`): os dois juntos, e
  nunca junto com um bbox.
- **`limit`** de 1 a 120 (default 100; em `get_lithology_by_area`, de 1 a 100) e **`offset`** a partir de 0.

## Limites da fonte

- **O portal não pagina** (`supportsPagination` false; `resultOffset` responde
  400). Toda busca baixa tudo o que casa e corta no cliente: `limit` e
  `offset` economizam resposta, não ida à fonte.
- Uma UF inteira de ocorrências (MG, 7.562 registros) leva ~4 s; filtre por
  substância ou bbox quando puder.
- `list_mineral_substances` baixa a camada inteira na primeira chamada (~20 s);
  as seguintes, por 24 h, saem de um cache em processo
  (`provenance.served_from_cache`).
- Terras raras: só por substância são 74 registros (~1,5 s); com
  `include_related_rocks=True`, 2.383 registros (~5,5 s), 96% deles
  pegmatitos — use quando o alvo for a rocha, não o elemento.
- Afloramentos: o maior município (São Félix do Xingu/PA) tem 3.000 pontos;
  1°×1° no Quadrilátero Ferrífero (MG), 8.572 pontos (3 MB) em ~3,5 s.
- Litoestratigrafia: 1°×1° traz ~60 unidades (311 polígonos) em ~0,5 s; o teto
  de 25 graus quadrados, ~350 unidades em ~4 s; um ponto, ~0,4 s. A resposta é
  derivada (`provenance.derived`): polígonos agregados por sigla, e
  `area_deg2` é a soma dos polígonos INTEIROS que tocam o recorte, não a área
  dentro dele.
- O portal frio pode levar bem mais na primeira chamada do processo (17 s
  medidos).

## Proveniência e citação

Toda resposta de dado traz um bloco `provenance` (URL da camada, WHERE efetiva,
instante da extração em UTC), uma lista `attribution`, o mesmo bloco em `_meta`
e um rodapé de texto. A fonte não declara licença de uso: o serviço publica só o
copyrightText "Serviço Geológico do Brasil - SGB - CPRM". Ao citar, use
"Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB".

O bloco diz também com que dificuldade o dado veio (`provenance.retrieval`):
quantas consultas ao portal, quantas tentativas e que anomalias foram superadas
(tempo esgotado, falha de rede, erro ou recusa do portal, limite de consultas,
resposta malformada). `unstable: true` quer dizer que o dado está certo, mas o
portal oscilou no caminho, e o rodapé ganha a linha "Obtenção instável". Diga isso
ao leitor em linguagem simples. `null` quando a resposta não foi ao portal (cache,
referência offline).
