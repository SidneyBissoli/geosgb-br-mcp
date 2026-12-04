# GeoSGB MCP — dados geológicos do Brasil no seu assistente de IA

[![CI](https://github.com/SidneyBissoli/geosgb-br-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/SidneyBissoli/geosgb-br-mcp/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![MCP](https://img.shields.io/badge/MCP-stdio%20%7C%20HTTP-1f6feb)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow)](https://github.com/SidneyBissoli/geosgb-br-mcp/blob/master/LICENSE)

🇺🇸 [Read in English](https://github.com/SidneyBissoli/geosgb-br-mcp/blob/master/README.md)

Servidor [MCP](https://modelcontextprotocol.io) que leva ao Claude, ao ChatGPT ou a qualquer
cliente MCP os dados do **GeoSGB**, o geoportal do **Serviço Geológico do Brasil (SGB/CPRM)**:
ocorrências minerais, afloramentos geológicos e as unidades do mapa geológico do Brasil.

Encontrar esses dados hoje exige conhecer o portal ArcGIS do SGB, os nomes das camadas e a
sintaxe das consultas. Com este servidor, geólogos, pesquisadores, estudantes e analistas do
setor mineral perguntam em português ("onde há terras raras em Goiás?") e recebem os
registros da fonte oficial, com coordenadas, município, status econômico e a referência de
onde cada dado veio.

> **Projeto independente.** Cliente comunitário dos serviços públicos do geoportal, sem
> vínculo com o Serviço Geológico do Brasil nem endosso dele. Os dados são do SGB; veja
> [Proveniência e licença dos dados](#proveniência-e-licença-dos-dados).

## Sumário

- [Perguntas que ele responde](#perguntas-que-ele-responde)
- [Instalação](#instalação)
- [Como usar](#como-usar)
- [Proveniência e licença dos dados](#proveniência-e-licença-dos-dados)
- [Tecnologias](#tecnologias)
- [Desenvolvimento e testes](#desenvolvimento-e-testes)
- [Como contribuir](#como-contribuir)
- [Licença](#licença)

## Perguntas que ele responde

Em linguagem natural, dentro do cliente MCP. O assistente escolhe a ferramenta e os filtros:

| Pergunta | O que o servidor faz |
|---|---|
| Quais substâncias minerais o SGB registra? | todas as substâncias da camada de ocorrências, com a grafia exata que a busca exige |
| Onde há ocorrências de terras raras em Goiás? | busca de terras raras em GO: Catalão, Ouvidor, Nova Roma… |
| Quais minerais ocorrem na região de Araxá (MG)? | ocorrências num retângulo em torno de Araxá: nióbio, fósforo, bário… |
| Quais minas de ouro estão cadastradas em Minas Gerais? | substância "Ouro", UF "MG", status econômico "Mina" |
| Liste ocorrências de lítio no Brasil | substância "Lítio", o país inteiro |
| Me dê os detalhes da ocorrência 40362 | o registro completo: cobalto, cobre, cromo, níquel, ouro e platina em komatiíto, província São Francisco, Passos (MG) |
| Que unidade geológica está sob Belo Horizonte? | consulta por ponto no mapa geológico 1:1.000.000 |
| Quais afloramentos o SGB descreveu em Ouro Preto? | afloramentos por UF e município |

Um exemplo de resposta, para a unidade sob o centro de Belo Horizonte (trecho; a resposta
completa traz também eras, períodos e o bloco de proveniência inteiro):

```json
{
  "count": 1,
  "units": [
    {
      "code": "A34bh",
      "name": "Complexo Belo Horizonte",
      "hierarchy": "Complexo",
      "lithotypes": "Biotita gnaisse, Gnaisse, Granodiorito, Migmatito, Ortognaisse",
      "age_min_ma": 2500.1,
      "age_max_ma": 3200.0,
      "eon_min": "Arqueano"
    }
  ]
}
```

E o rodapé que acompanha toda resposta, para quem lê só o texto:

```text
---
Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB · https://geoportal.sgb.gov.br/server/rest/services/geologia/litoestratigrafia_1000000/MapServer/0/query?where=1%3D1&f=json&geometry=-43.94%2C-19.92&geometryType=esriGeometryPoint&spatialRel=esriSpatialRelIntersects&inSR=4326 · extraído em 04/12/2026 às 00:55 (UTC)
Licença: Serviço Geológico do Brasil - CPRM (copyrightText do serviço; a fonte não declara licença de uso).
```

## Instalação

### Remoto (sem instalar nada)

O servidor está hospedado em **`https://geosgb.sidneybissoli.com/mcp`** (Streamable HTTP, sem
conta nem chave). No Claude, acrescente como conector personalizado (*Settings → Connectors →
Add custom connector*) com esse endereço. No Claude Code:

```bash
claude mcp add --transport http geosgb https://geosgb.sidneybissoli.com/mcp
```

Qualquer cliente que fale Streamable HTTP usa o mesmo endereço. Para rodar o servidor na sua
própria máquina, siga as seções abaixo.

### Pré-requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (recomendado), que baixa o
  Python e as dependências sozinho; **ou** Python 3.10 ou mais novo, com `pip`.
- Acesso à internet: as consultas vão ao geoportal do SGB na hora da pergunta.
- Nenhuma conta, chave ou cadastro.

### Claude Desktop

Abra o arquivo de configuração (*Settings → Developer → Edit Config*) e acrescente:

```json
{
  "mcpServers": {
    "geosgb": {
      "command": "uvx",
      "args": ["geosgb-mcp"]
    }
  }
}
```

Reinicie o Claude Desktop. As ferramentas aparecem sob o nome `geosgb`.

### Claude Code

```bash
claude mcp add geosgb -- uvx geosgb-mcp
```

### Outros clientes MCP

Serve qualquer cliente que rode servidores por stdio, com o mesmo comando:

```bash
uvx geosgb-mcp
```

### Com pip

```bash
pip install geosgb-mcp
geosgb-mcp
```

### A partir do código

```bash
git clone https://github.com/SidneyBissoli/geosgb-br-mcp
cd geosgb-br-mcp
pip install -e .
geosgb-mcp            # ou: python -m geosgb_mcp.server
```

## Como usar

### Ferramentas

| Ferramenta | Para quê | Filtro obrigatório |
|---|---|---|
| `search_mineral_occurrences` | Ocorrências minerais por substância, UF, município, status econômico e/ou retângulo | nenhum |
| `search_rare_earth_occurrences` | Busca pronta de terras raras por UF e/ou retângulo | nenhum |
| `get_occurrence_details` | O registro completo de uma ocorrência: rochas, província, folha, projeto | o `id` |
| `list_mineral_substances` | Todas as substâncias, com a grafia exata que a busca exige | — |
| `get_geological_outcrops` | Afloramentos: rocha descrita em campo, não minério | UF + município, ou retângulo de até 1 grau quadrado |
| `get_lithology_by_area` | Unidades do mapa geológico 1:1.000.000 num retângulo ou sob um ponto | retângulo de até 25 graus quadrados, ou um ponto |
| `search` / `fetch` | Contrato Deep Research do ChatGPT: acha substâncias e províncias minerais e lê um documento | — |

Todas são somente leitura. Um pedido sem o filtro obrigatório é recusado antes de ir ao
portal, com uma mensagem que diz o que faltou.

### Recursos (resources)

Lidos sem ir ao portal:

- `geosgb://guide`: o guia de uso, com o fluxo das ferramentas, o que cada filtro aceita e
  os limites da fonte.
- `geosgb://reference/substances`: as substâncias e as províncias minerais cadastradas, com
  o número de ocorrências de cada uma.

### Como preencher os filtros

- **UF** é a sigla em maiúsculas: `"MG"`, não `"mg"` nem `"Minas"`.
- **Substância e município seguem a grafia da fonte, com acento.** "Nióbio" encontra
  centenas de ocorrências; "Niobio" não encontra nenhuma. Na dúvida, o assistente consulta
  `list_mineral_substances`.
- **Status econômico** é um de quatro valores: "Mina", "Garimpo", "Indeterminado" ou
  "Não explotado".
- **Retângulo (bbox)** em graus WGS84, com os quatro cantos (`bbox_xmin`, `bbox_ymin`,
  `bbox_xmax`, `bbox_ymax`) ou nenhum.
- **Terras raras:** por padrão a busca olha a substância. Com `include_related_rocks=True`
  soma as rochas que costumam hospedá-las e traz muito mais registros, quase todos
  pegmatitos; use quando o alvo for a rocha, não o elemento.

### O que esperar da fonte

O geoportal do SGB não pagina: cada consulta baixa tudo o que casa com o filtro, e o corte
em `limit`/`offset` é feito depois, em ordem crescente de id (`limit` vai até 120, ou 100
unidades geológicas, para que uma página caiba no que o cliente recebe; `total_count` diz
quantos há). Uma busca filtrada costuma responder em menos de um
segundo; uma UF inteira de ocorrências leva alguns segundos; a lista completa de substâncias
leva uns 20 segundos na primeira vez e depois sai de um cache por 24 horas. Com o portal
"frio", a primeira chamada pode demorar bem mais. É por isso que afloramentos e unidades
geológicas exigem recorte: são centenas de milhares de pontos e dezenas de milhares de
polígonos.

Em `get_lithology_by_area` a resposta é calculada pelo servidor: o portal devolve polígonos
e o servidor os agrupa por unidade. O campo `area_deg2` soma a área dos polígonos inteiros
que tocam o recorte, em graus quadrados. Serve para ordenar as unidades, não para medir a
área dentro do recorte.

## Proveniência e licença dos dados

Toda resposta diz de onde veio, em três lugares:

- no bloco `provenance` do resultado: camada consultada, filtro aplicado, URL que reproduz
  a consulta no portal, instante da extração e com que dificuldade o dado veio
  (`retrieval`: consultas ao portal, tentativas e anomalias superadas no caminho — tempo
  esgotado, erro do portal, resposta malformada; `unstable: true` quando o portal oscilou,
  e uma linha do rodapé avisa);
- no `_meta` da resposta, para clientes que auditam ou exibem a fonte;
- no rodapé de texto mostrado acima, para clientes que só mostram texto.

O SGB não declara licença de uso para esses serviços: publica apenas o aviso "Serviço
Geológico do Brasil - CPRM" e informa em [sgb.gov.br/dados-abertos](https://www.sgb.gov.br/dados-abertos)
não ter Plano de Dados Abertos. Ao usar os dados, cite:
**Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB**.

## Tecnologias

- Python 3.10+, com o [SDK oficial do MCP](https://github.com/modelcontextprotocol/python-sdk)
- [httpx](https://www.python-httpx.org/) para as consultas ao portal ArcGIS REST do SGB
- [Pydantic](https://docs.pydantic.dev/) para os esquemas de entrada e saída que o servidor
  publica ao cliente
- pytest e jsonschema nos testes; [mcpscore](https://pypi.org/project/mcpscore/) na
  auditoria de conformidade MCP

## Desenvolvimento e testes

```bash
pip install -e ".[dev]"
pytest                       # suíte offline, com o portal simulado (é a do CI)
INTEGRATION_TESTS=1 pytest   # inclui as suítes contra o geoportal real
```

A suíte offline sobe o servidor de verdade numa sessão MCP em memória e confere cada
ferramenta contra o esquema que ela publica. O CI também audita o servidor com o `mcpscore`
e exige nota máxima. Toda semana um job confere se os serviços do portal continuam com os
campos e formatos que o servidor espera.

Cada ferramenta é testada em quatro camadas, a partir de uma tabela de casos com argumentos
fixos e conferência de conteúdo (`tests/support/tool_cases.py`):

1. **Cobertura** (`tests/test_tool_coverage.py`, offline): toda ferramenta que o servidor
   lista tem caso, gravação, consulta de escolha de ferramenta, pergunta de resposta e pior
   caso para os portões de tamanho; e toda ferramenta com `limit` tem `offset`.
2. **Ao vivo** (`tests/test_tools_live.py` e `tests/test_tamanho.py`, com
   `INTEGRATION_TESTS=1`): cada caso contra o portal real, e o pior caso de cada ferramenta
   dentro dos ~80 mil caracteres que um cliente recebe.
3. **Reprodução** (`tests/test_tool_replay.py`, offline): cada caso contra a resposta
   gravada do portal em `tests/fixtures/tools/`, escrita só por
   `python scripts/record_tool_fixtures.py [id do caso]`.
4. **Avaliações** com modelo real: `python -m evals.run_answers` faz uma pergunta por
   ferramenta pelo `claude -p` e confere os fatos da resposta; `python -m evals.run_selection`
   mede a escolha de ferramenta pela API da Anthropic (paga; pede `ANTHROPIC_API_KEY`).

Dois scripts regeneram os arquivos de `src/geosgb_mcp/data/`:
`python scripts/gerar_referencia.py` (a lista de substâncias e províncias, lida do portal)
e `uv run --no-project --with pillow python scripts/gerar_icone.py` (o ícone).

## Como contribuir

- **Achou um erro ou um dado estranho?** Abra uma
  [issue](https://github.com/SidneyBissoli/geosgb-br-mcp/issues) com a pergunta feita, a
  ferramenta e os filtros usados e o que esperava ver.
- **Quer propor uma mudança?** Abra uma issue antes de um pull request grande, para
  combinarmos o desenho. No pull request, rode `pytest` e acrescente testes para o que mudou.

## Licença

Código sob a licença [MIT](https://github.com/SidneyBissoli/geosgb-br-mcp/blob/master/LICENSE). Os dados consultados são do Serviço Geológico do Brasil;
veja [Proveniência e licença dos dados](#proveniência-e-licença-dos-dados).
