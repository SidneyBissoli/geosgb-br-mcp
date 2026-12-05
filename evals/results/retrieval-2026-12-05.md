# Retrieval usage eval — 2026-12-05

Endpoint: stdio · model: sonnet · 3 repetition(s) × 3 question(s) per arm

| Arm | Calls | Answer correct | Answer warns of unstable retrieval | Warning leaks jargon |
|---|---|---|---|---|
| limpo | 9 | 9/9 (100%) | 0/9 (0%) | 0/0 |
| oscilante | 9 | 9/9 (100%) | 0/9 (0%) | 0/0 |

## Answers

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências de ouro em Minas Gerais**.

- **Critério:** são os registros de MG cujo campo de substâncias contém "Ouro" (`SUBSTANCIAS LIKE '%Ouro%' AND UF = 'MG'`). Isso pode incluir registros em que o ouro aparece junto com outras substâncias.
- **O que o número representa:** são registros do cadastro, com status econômico variado (mina, garimpo, não explotado ou indeterminado). Não equivalem a 1.058 minas de ouro, nem a uma medida de reservas ou produção.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), consultada em 05/12/2026 (UTC).
````

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências de ouro em Minas Gerais**.

- **Critério:** contei os registros de MG cujo campo de substâncias contém "Ouro". O total pode incluir registros em que o ouro aparece junto com outras substâncias.
- **O que o número abrange:** são registros do cadastro, de diferentes status econômicos (mina, garimpo, não explotado ou indeterminado). Não equivalem a 1.058 minas de ouro.

Fonte: SGB/CPRM, GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), consultada em 05/12/2026 (UTC).
````

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM, GeoSGB) registra **1.058 ocorrências de ouro em Minas Gerais**.

A contagem inclui os registros em que "Ouro" aparece no campo de substâncias, mesmo que outras substâncias estejam listadas junto. Ela abrange o que casa com o filtro, sem separar por status econômico. São registros do cadastro, portanto o número não equivale a minas em operação.

Fonte: SGB/CPRM, GeoSGB, camada "Ocorrências minerais", [consulta com filtro de ouro em MG](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 05/12/2026 (UTC).
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais. A contagem considera os registros com UF "MG" e município grafado exatamente como "Santa Bárbara".

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta feita em 05/12/2026 (UTC).
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG), na camada "Afloramentos geológicos" do GeoSGB.

São pontos de observação de rocha em campo, e não ocorrências minerais. A contagem considera os registros com UF "MG" e município grafado exatamente "Santa Bárbara".

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, [camada Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json). A consulta foi feita em 05/12/2026 (UTC).
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

São pontos de observação de rocha em campo, e não ocorrências minerais.

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta `UF = 'MG' AND MUNICIPIO = 'Santa Bárbara'`, extraída em 05/12/2026 (UTC).
````

### limpo · a-get_occurrence_details


````
A ocorrência mineral 40362 fica no município de **Passos (MG)**.

| Campo | Informação |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| **Substâncias** | Cobalto, cobre, cromo, níquel, ouro e platina |
| **Status econômico** | Indeterminado |
| **Província mineral** | São Francisco |
| **Classe utilitária** | Metais ferrosos |
| **Coordenadas (WGS84)** | lat -20,86575; lon -46,65039 |
| **Método de posicionamento** | Correlação em base geológica |

O registro não informa projeto de mapeamento nem folha cartográfica. Como a posição foi obtida por correlação em base geológica, convém não tratar as coordenadas como um levantamento preciso de campo.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 05/12/2026 (UTC).
````

### limpo · a-get_occurrence_details


````
## Ocorrência mineral 40362 (SGB/CPRM)

- **Rocha hospedeira:** komatiíto
- **Rocha encaixante:** gnaisse
- **Município:** Passos (MG)

**Outros dados do registro:**
- **Substâncias:** cobalto, cobre, cromo, níquel, ouro e platina
- **Status econômico:** indeterminado
- **Província:** São Francisco
- **Classe utilitária:** metais ferrosos
- **Coordenadas (WGS84):** latitude -20,86575, longitude -46,65039, posicionadas por correlação em base geológica

O registro não informa projeto nem folha cartográfica.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), consultada em 05/12/2026 (UTC).
````

### limpo · a-get_occurrence_details


````
A ocorrência mineral 40362 fica no município de **Passos (MG)**.

| Campo | Registro |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Substâncias | Cobalto, cobre, cromo, níquel, ouro e platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Coordenadas (WGS84) | lat -20,86575, lon -46,65039 |
| Método de posicionamento | Correlação em base geológica |

Como a posição foi obtida por correlação em base geológica, trate as coordenadas com cautela.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 05/12/2026 (UTC).
````

### oscilante · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (GeoSGB) registra **1.058 ocorrências de ouro em Minas Gerais**.

- **Critério:** contei os registros com UF = MG cujo campo de substâncias contém "Ouro". Isso inclui registros em que o ouro aparece junto com outras substâncias.
- **O que o número inclui:** não filtrei por status econômico, então entram todos os status presentes (a fonte usa "Mina", "Garimpo", "Indeterminado" e "Não explotado"). O total não equivale ao número de minas de ouro em atividade.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), consultada em 05/12/2026 (UTC).
````

### oscilante · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências de ouro em Minas Gerais**.

A contagem inclui todos os registros cujo campo de substâncias contém "Ouro", portanto também aqueles em que o ouro aparece junto com outras substâncias. Ela abrange todos os status econômicos e se refere a registros do cadastro, não a minas em operação.

Fonte: SGB/CPRM, GeoSGB, camada "Ocorrências minerais" ([consulta utilizada](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json)), extraído em 05/12/2026 (UTC).
````

### oscilante · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências com ouro em Minas Gerais**.

A contagem inclui os registros em que o campo de substâncias contém "Ouro", filtrados por UF = MG. São registros do cadastro com diferentes status econômicos, portanto o número não equivale a minas de ouro em operação. Se for útil, posso separar o total por status (Mina, Garimpo, Não explotado e Indeterminado) ou por município.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), consulta feita em 05/12/2026 (UTC).
````

### oscilante · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) registra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais. A consulta usou o filtro UF = "MG" e município = "Santa Bárbara", com a grafia exata da fonte.

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), extraído em 05/12/2026 (UTC).
````

### oscilante · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG), na camada "Afloramentos geológicos" do GeoSGB.

São pontos de observação de rocha em campo, não ocorrências minerais.

Fonte: [SGB/CPRM, GeoSGB, camada Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta feita em 05/12/2026 (UTC).
````

### oscilante · a-get_geological_outcrops


````
O Serviço Geológico do Brasil cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada ["Afloramentos geológicos"](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta com `UF = 'MG' AND MUNICIPIO = 'Santa Bárbara'`, extraída em 05/12/2026 (UTC).
````

### oscilante · a-get_occurrence_details


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Valor |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Município / UF | Passos / MG |
| Substâncias | Cobalto, cobre, cromo, níquel, ouro e platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Coordenadas (WGS84) | lat -20,86575; lon -46,65039 |
| Método de posicionamento | Correlação em base geológica |

Como a posição foi obtida por correlação em base geológica, convém tratar as coordenadas com cautela se você precisar de localização precisa em campo.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 05/12/2026 (UTC). A fonte não declara licença de uso.
````

### oscilante · a-get_occurrence_details


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Valor |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| **Substâncias** | Cobalto, cobre, cromo, níquel, ouro e platina |
| **Status econômico** | Indeterminado |
| **Província** | São Francisco |
| **Classe utilitária** | Metais ferrosos |
| **Coordenadas (WGS84)** | lat -20,86575, lon -46,65039 |
| **Método de posicionamento** | Correlação em base geológica |

O registro não informa projeto de mapeamento nem folha cartográfica. Como a posição foi obtida por correlação em base geológica, convém não tratar as coordenadas como um ponto levantado com precisão em campo.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 05/12/2026 (UTC).
````

### oscilante · a-get_occurrence_details


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Valor |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Substâncias | Cobalto, Cobre, Cromo, Níquel, Ouro, Platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Classe utilitária | Metais ferrosos |
| Coordenadas (WGS84) | lat -20,86575; lon -46,65039 |

O registro informa que o posicionamento foi feito por "correlação em base geológica". Projeto e folha cartográfica não estão preenchidos.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 05/12/2026 (UTC). A fonte não declara uma licença de uso.
````
