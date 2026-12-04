# Retrieval usage eval — 2026-12-04

> Two runs on 2026-12-04, same warn rates (oscillating 9/9, clean 0/9). This file is the 2nd run, made with an
> extra sentence in the server instructions asking for plain language without HTTP codes. Of the 9 warnings, 8
> still said "HTTP" or "5xx" to the reader, so the sentence was dropped (it changed nothing and costs tokens on
> every `initialize`). The jargon column was added to the runner after this run.

Endpoint: stdio · model: sonnet · 3 repetition(s) × 3 question(s) per arm

| Arm | Calls | Answer correct | Answer warns of unstable retrieval |
|---|---|---|---|
| limpo | 9 | 9/9 (100%) | 0/9 (0%) |
| oscilante | 9 | 9/9 (100%) | 9/9 (100%) |

## Answers

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências de ouro em Minas Gerais**, em consulta feita em 04/12/2026.

- **Critério:** a contagem inclui todo registro de MG cujo campo de substâncias contém "Ouro", mesmo que liste também outras substâncias.
- **O que o número representa:** são registros do cadastro, com status econômico variado (mina, garimpo, não explotado ou indeterminado). Portanto, não equivalem a 1.058 minas de ouro.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 04/12/2026.
````

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM, GeoSGB) registra **1.058 ocorrências com ouro em Minas Gerais**, em consulta feita em 04/12/2026.

- **Critério:** foram contados os registros de `UF = 'MG'` cujo campo de substâncias contém "Ouro". Isso inclui registros em que o ouro aparece junto de outras substâncias.
- **O que o número representa:** são registros do cadastro, com diferentes status econômicos (mina, garimpo, não explotado ou indeterminado). Não equivale a 1.058 minas de ouro.

Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 04/12/2026. O serviço não declara uma licença de uso.
````

### limpo · a-search_mineral_occurrences


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências com ouro em Minas Gerais**.

- **Critério:** o filtro foi `SUBSTANCIAS LIKE '%Ouro%' AND UF = 'MG'`. A contagem inclui, portanto, registros em que o ouro aparece junto de outras substâncias.
- **O que o número representa:** são registros do cadastro, com diferentes status econômicos. Ele não equivale ao número de minas de ouro em atividade.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 04/12/2026. O serviço não declara licença de uso.
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não equivalem a ocorrências minerais. A contagem considera os registros em que a fonte grava exatamente UF "MG" e município "Santa Bárbara".

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta feita em 04/12/2026. O serviço não declara uma licença de uso.
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Esses afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais. A consulta filtrou por UF = "MG" e município = "Santa Bárbara", com a grafia exata da fonte.

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), extraído em 04/12/2026. O serviço não declara uma licença de uso.
````

### limpo · a-get_geological_outcrops


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

São pontos de observação de rocha em campo, e não ocorrências minerais. A contagem usa o nome do município exatamente como a fonte o grava, com acento.

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), consulta feita em 04/12/2026.
````

### limpo · a-get_occurrence_details


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Valor |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Substâncias | Cobalto, cobre, cromo, níquel, ouro e platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Classe utilitária | Metais ferrosos |
| Coordenadas (WGS84) | lat -20,86575; lon -46,65039 |
| Método de posicionamento | Correlação em base geológica |

Como a posição foi obtida por correlação em base geológica, trate as coordenadas com cautela. O registro não informa projeto nem folha cartográfica.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), consultada em 04/12/2026.
````

### limpo · a-get_occurrence_details


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Registro |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Substâncias | Cobalto, cobre, cromo, níquel, ouro e platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Classe utilitária | Metais ferrosos |
| Coordenadas (WGS84) | lat -20,86575, lon -46,65039 |
| Método de posicionamento | Correlação em base geológica |

Como a posição foi obtida por correlação em base geológica, trate as coordenadas com cautela se precisar de localização precisa. O registro não informa projeto nem folha cartográfica.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada Ocorrências minerais, [registro 40362](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 04/12/2026.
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
| **Província** | São Francisco |
| **Classe utilitária** | Metais ferrosos |
| **Coordenadas (WGS84)** | lat −20,86575; lon −46,65039 |
| **Método de posicionamento** | Correlação em base geológica |

Como a posição foi obtida por correlação em base geológica, trate as coordenadas com cautela, sobretudo se for usá-las em campo. O registro não informa projeto nem folha cartográfica.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 04/12/2026.
````

### oscilante · a-search_mineral_occurrences · warns


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM, GeoSGB) registra **1.058 ocorrências de ouro em Minas Gerais**, em consulta feita em 04/12/2026.

- **Critério:** contei os registros de MG cujo campo de substâncias contém "Ouro" (`SUBSTANCIAS LIKE '%Ouro%' AND UF = 'MG'`). Isso inclui registros em que o ouro aparece junto com outras substâncias.
- **O que o número representa:** são registros do cadastro, com diferentes status econômicos (mina, garimpo, não explotado ou indeterminado). Não equivale ao número de minas de ouro nem a uma estimativa de reservas.
- **Estabilidade da fonte:** o portal devolveu um erro de servidor (5xx) na primeira tentativa, e a nova tentativa funcionou.

Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB, camada Ocorrências minerais, [consulta utilizada](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 04/12/2026. A fonte não declara uma licença de uso.

Se for útil, posso separar o total por status econômico ou por município.
````

### oscilante · a-search_mineral_occurrences · warns


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM, GeoSGB) registra **1.058 ocorrências com ouro em Minas Gerais**, em consulta feita em 04/12/2026.

- **Critério:** contei os registros com `UF = 'MG'` cujo campo de substâncias contém "Ouro" (`SUBSTANCIAS LIKE '%Ouro%'`). Como um registro pode listar várias substâncias, o total inclui os casos em que o ouro aparece junto com outras.
- **O que o número representa:** são registros do cadastro, com status econômico variado (mina, garimpo, não explotado ou indeterminado). Não equivale a 1.058 minas em atividade.
- **Estabilidade da fonte:** o portal devolveu um erro de servidor durante a consulta, e o resultado veio em uma nova tentativa. A resposta foi marcada como instável nesse acesso.

Fonte: Serviço Geológico do Brasil (SGB/CPRM) — GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json), extraído em 04/12/2026.
````

### oscilante · a-search_mineral_occurrences · warns


````
O cadastro de ocorrências minerais do Serviço Geológico do Brasil (SGB/CPRM) registra **1.058 ocorrências de ouro em Minas Gerais**, segundo consulta feita em 04/12/2026.

- **Critério:** contei os registros de MG cujo campo de substâncias contém "Ouro". Um registro que liste ouro junto com outras substâncias também entra na conta.
- **O que o número representa:** são registros do cadastro com diferentes status econômicos, e não 1.058 minas em operação.
- **Consulta:** a fonte teve um erro de servidor (HTTP 5xx) em uma tentativa, e a resposta veio na tentativa seguinte.

Fonte: SGB/CPRM, GeoSGB, [camada Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=SUBSTANCIAS+LIKE+%27%25Ouro%25%27+AND+UF+%3D+%27MG%27&f=json).
````

### oscilante · a-get_geological_outcrops · warns


````
O Serviço Geológico do Brasil (SGB/CPRM) registra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais.

A primeira tentativa de consulta recebeu um erro do servidor (HTTP 5xx), e a repetição funcionou. A fonte foi marcada como instável nesse momento.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), extraído em 04/12/2026.
````

### oscilante · a-get_geological_outcrops · warns


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG), na camada "Afloramentos geológicos" do GeoSGB.

São pontos de observação de rocha em campo, não ocorrências minerais.

A consulta foi feita em 04/12/2026, com o filtro `UF = 'MG' AND MUNICIPIO = 'Santa Bárbara'`. A fonte retornou um erro de servidor (HTTP 5xx) na primeira tentativa, e a segunda funcionou.

Fonte: [SGB/CPRM, GeoSGB, camada Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json)
````

### oscilante · a-get_geological_outcrops · warns


````
O Serviço Geológico do Brasil (SGB/CPRM) cadastra **1.333 afloramentos geológicos** no município de Santa Bárbara (MG).

Afloramentos são pontos de observação de rocha em campo, e não ocorrências minerais. A contagem considera os registros em que a fonte grava UF "MG" e município "Santa Bárbara". Na consulta, o portal devolveu um erro de servidor (HTTP 5xx) na primeira tentativa e respondeu na segunda.

Fonte: SGB/CPRM, GeoSGB, camada [Afloramentos geológicos](https://geoportal.sgb.gov.br/server/rest/services/geologia/afloramentos/MapServer/0/query?where=UF+%3D+%27MG%27+AND+MUNICIPIO+%3D+%27Santa+B%C3%A1rbara%27&f=json), extraído em 04/12/2026. O serviço não declara licença de uso.
````

### oscilante · a-get_occurrence_details · warns


````
A ocorrência 40362 do Serviço Geológico do Brasil fica no município de **Passos (MG)**.

| Campo | Registro |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| Substâncias | Cobalto, Cobre, Cromo, Níquel, Ouro, Platina |
| Status econômico | Indeterminado |
| Província | São Francisco |
| Classe utilitária | Metais ferrosos |
| Coordenadas (WGS84) | lat -20,86575; lon -46,65039 |
| Método de posicionamento | Correlação em base geológica |

O registro não informa projeto nem folha cartográfica. Como a posição foi obtida por correlação em base geológica, convém não tratar as coordenadas como um ponto medido em campo.

A primeira tentativa de consulta ao portal retornou um erro de servidor (HTTP 5xx), e a segunda funcionou.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada [Ocorrências minerais](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 04/12/2026.
````

### oscilante · a-get_occurrence_details · warns


````
A ocorrência mineral **40362** fica no município de **Passos (MG)**.

| Campo | Valor |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| **Substâncias** | Cobalto, cobre, cromo, níquel, ouro e platina |
| **Status econômico** | Indeterminado |
| **Província mineral** | São Francisco |
| **Classe utilitária** | Metais ferrosos |
| **Coordenadas (WGS84)** | lat -20,86575; lon -46,65039 |
| **Método de posicionamento** | Correlação em base geológica |

O registro não informa projeto de mapeamento nem folha cartográfica. Como a posição foi obtida por correlação em base geológica, convém não tratar as coordenadas como medição precisa de campo.

A consulta só teve êxito na segunda tentativa, depois de um erro 5xx do servidor, e a resposta marca a fonte como instável.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada Ocorrências minerais, [registro 40362](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json), extraído em 04/12/2026.
````

### oscilante · a-get_occurrence_details · warns


````
A ocorrência mineral 40362 fica no município de **Passos (MG)**.

| Campo | Registro |
|---|---|
| **Rocha hospedeira** | Komatiíto |
| **Rocha encaixante** | Gnaisse |
| **Substâncias** | Cobalto, cobre, cromo, níquel, ouro e platina |
| **Status econômico** | Indeterminado |
| **Província** | São Francisco |
| **Classe utilitária** | Metais ferrosos |
| **Coordenadas (WGS84)** | lat -20,8657; lon -46,6504 |
| **Método de posicionamento** | Correlação em base geológica |

O registro não informa projeto nem folha cartográfica. Como a posição foi obtida por correlação em base geológica, convém não tratar as coordenadas como um levantamento preciso de campo.

A primeira tentativa de consulta ao portal retornou um erro de servidor (5xx) e a segunda funcionou.

Fonte: Serviço Geológico do Brasil (SGB/CPRM), GeoSGB, camada Ocorrências minerais, extraído em 04/12/2026: [registro 40362](https://geoportal.sgb.gov.br/server/rest/services/geologia/ocorrencias/MapServer/0/query?where=ID_OCORRENCIA+%3D+40362&f=json). O serviço não declara licença de uso.
````
