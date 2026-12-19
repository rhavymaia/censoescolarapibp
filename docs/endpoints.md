# Censo Escolar API — Endpoints

API REST com dados do Censo Escolar da Educação Básica (INEP), dos anos de 2021 a 2025.

- **URL base:** `http://127.0.0.1:8000/v1`
- **Formato:** JSON (UTF-8) na entrada e na saída.
- **Documentação interativa:** `http://127.0.0.1:8000/docs` (Swagger) e `http://127.0.0.1:8000/redoc`.

## Sumário

| Método | Rota | Descrição |
|---|---|---|
| GET | [`/`](#get-) | Versão da API |
| GET | [`/health`](#get-health) | Verificação de saúde |
| GET | [`/instituicoesensino`](#get-instituicoesensino) | Lista paginada de instituições |
| POST | [`/instituicoesensino`](#post-instituicoesensino) | Cadastra uma instituição |
| GET | [`/instituicoesensino/{id}`](#get-instituicoesensinoid) | Busca uma instituição |
| PUT | [`/instituicoesensino/{id}`](#put-instituicoesensinoid) | Atualiza uma instituição |
| DELETE | [`/instituicoesensino/{id}`](#delete-instituicoesensinoid) | Remove uma instituição |
| GET | [`/instituicoesensino/{id}/cursos`](#get-instituicoesensinoidcursos) | Cursos técnicos de uma instituição |
| GET | [`/instituicoesensino/indicadores`](#get-instituicoesensinoindicadores) | Indicadores de infraestrutura (síncrono) |
| GET | [`/instituicoesensino/indicadores/polling`](#indicadores-assíncronos-com-polling) | Cria uma tarefa de cálculo dos indicadores |
| GET | [`/instituicoesensino/indicadores/{task_id}/status`](#get-instituicoesensinoindicadorestask_idstatus) | Andamento da tarefa |
| GET | [`/instituicoesensino/indicadores/{task_id}/resultado`](#get-instituicoesensinoindicadorestask_idresultado) | Resultado da tarefa |
| GET | [`/municipios/resumo`](#get-municipiosresumo) | Resumo de instituições e matrículas por município |
| GET | [`/ufs`](#get-ufs) | Lista das UFs |
| GET | [`/ufs/{co_uf}/municipio`](#get-ufsco_ufmunicipio) | Municípios de uma UF |
| GET | [`/municipios`](#get-municipios) | Lista paginada de municípios |

---

## Conceitos gerais

### Uma linha por escola por ano
Cada instituição de ensino aparece **uma vez para cada ano do censo** em que teve matrícula. O par
`co_entidade` (código INEP da escola) + `nu_ano_censo` é único entre as instituições ativas.

O `id` identifica a **escola em um ano**: a mesma escola tem um `id` diferente em cada ano.
Os `id`s são gerados na carga (`init-db`) e **mudam a cada nova carga**. Para identificar uma escola de
forma estável, use `co_entidade` + `nu_ano_censo`.

### Ano do censo (`nu_ano_censo`)
Os endpoints de indicadores e de resumo aceitam `nu_ano_censo` como parâmetro de query **opcional**:

- **Informado:** usa o ano pedido. Se não houver dados desse ano, devolve `404`.
- **Omitido:** usa o **ano mais recente carregado** (hoje, 2025).

A resposta sempre informa o ano usado, no campo `nu_ano_censo`.

Na listagem de instituições, `nu_ano_censo` é só um filtro: sem ele, todos os anos são listados.

### Paginação
Os endpoints de lista aceitam:

| Parâmetro | Tipo | Padrão | Regras |
|---|---|---|---|
| `page` | inteiro | `1` | `>= 1` |
| `per_page` | inteiro | `10` | de `1` a `100` |

E devolvem o bloco `pagination`:

```json
"pagination": {
  "page": 2,
  "per_page": 10,
  "total": 178766,
  "total_pages": 17877
}
```

| Campo | Descrição |
|---|---|
| `page` | Página devolvida |
| `per_page` | Itens por página |
| `total` | Total de itens (considerando os filtros) |
| `total_pages` | Total de páginas (`0` quando não há itens) |

Uma página além da última devolve `data: []`, sem erro.

> Páginas muito altas sem filtro de ano ficam lentas (por exemplo, a página 89.000 da listagem de
> instituições leva cerca de 3 s). Prefira filtrar por ano.

### Remoção lógica
O `DELETE` não apaga a linha: ele preenche `deleted_at`. Instituições removidas deixam de aparecer em
**todos** os endpoints (listagem, busca, cursos, indicadores e resumo), e o par escola/ano fica livre para
um novo cadastro.

### Parâmetros desconhecidos
- **Query:** parâmetros desconhecidos são ignorados.
- **Corpo (POST/PUT):** campos desconhecidos são **recusados** com `400`, inclusive `id` e `created`.

---

## Erros

Todos os erros têm corpo JSON. Há dois formatos:

**Erro de validação (`400`):**
```json
{
  "erro": "Dados inválidos",
  "campos": {
    "sg_uf": ["String should have at least 2 characters"],
    "co_uf": ["Field required"]
  }
}
```

O texto de `erro` indica a origem:

| `erro` | Quando |
|---|---|
| `Parâmetros de paginação inválidos` | `page` ou `per_page` inválidos |
| `Parâmetros inválidos` | Outro parâmetro de query inválido (por exemplo, `co_uf=abc`) |
| `Dados inválidos` | Corpo do POST/PUT inválido, malformado ou com campo desconhecido |

`campos` é um objeto com o nome de cada campo e a lista de mensagens de erro dele. As mensagens vêm do
Pydantic, em inglês.

**Demais erros:**
```json
{ "mensagem": "Instituição de ensino não encontrada" }
```

| Status | Quando | `mensagem` |
|---|---|---|
| `404` | Instituição não existe ou foi removida | `Instituição de ensino não encontrada` |
| `404` | `co_uf` não existe | `UF {co_uf} não encontrada` |
| `404` | Não há dados do ano pedido | `Ano do censo {ano} não encontrado` |
| `404` | Banco sem nenhum ano carregado | `Nenhum ano do censo carregado` |
| `404` | `{id}` não numérico na rota | `Recurso não encontrado` |
| `404` | `task_id` desconhecido ou expirado | `Tarefa não encontrada` |
| `409` | Escola já cadastrada no mesmo ano | `Instituição já cadastrada para o ano informado` |
| `409` | Resultado de tarefa pedido antes de terminar | `Resultado ainda não disponível` |
| `500` | Falha de acesso ao banco | `Problema ao estabelecer a conexão` |

---

## Instituição de ensino — campos

Usados no corpo do POST/PUT e nas respostas de instituição.

| Campo | Tipo | Obrigatório na entrada | Regras | Descrição |
|---|---|---|---|---|
| `id` | inteiro | — (só saída) | | Identificador da escola **naquele ano** |
| `no_entidade` | texto | sim | 1 a 255 caracteres | Nome da escola |
| `co_entidade` | texto | sim | mínimo 1 caractere; **precisa ser string** (`"25096850"`, não `25096850`) | Código INEP da escola |
| `no_uf` | texto | sim | 1 a 255 caracteres | Nome da UF |
| `sg_uf` | texto | sim | exatamente 2 caracteres | Sigla da UF |
| `co_uf` | inteiro | sim | | Código IBGE da UF |
| `no_municipio` | texto | sim | 1 a 255 caracteres | Nome do município |
| `co_municipio` | inteiro | sim | | Código IBGE do município (7 dígitos) |
| `nu_ano_censo` | inteiro | sim | `>= 0` | Ano do censo |
| `qt_mat_bas` | inteiro | sim | `>= 0` | Matrículas na educação básica (total) |
| `qt_mat_inf` | inteiro | sim | `>= 0` | Matrículas na educação infantil |
| `qt_mat_fund` | inteiro | sim | `>= 0` | Matrículas no ensino fundamental |
| `qt_mat_med` | inteiro | sim | `>= 0` | Matrículas no ensino médio |
| `qt_mat_prof` | inteiro | sim | `>= 0` | Matrículas na educação profissional |
| `qt_mat_eja` | inteiro | sim | `>= 0` | Matrículas na educação de jovens e adultos (EJA) |
| `qt_mat_esp` | inteiro | sim | `>= 0` | Matrículas na educação especial |
| `in_internet` | booleano ou `null` | não | | Possui internet |
| `in_biblioteca` | booleano ou `null` | não | | Possui biblioteca |
| `in_laboratorio_informatica` | booleano ou `null` | não | | Possui laboratório de informática |
| `in_quadra_esportes` | booleano ou `null` | não | | Possui quadra de esportes |
| `in_acessibilidade_inexistente` | booleano ou `null` | não | | **Não** possui recursos de acessibilidade |
| `in_agua_potavel` | booleano ou `null` | não | | Fornece água potável |
| `in_esgoto_inexistente` | booleano ou `null` | não | | **Não** possui esgotamento sanitário |
| `created` | data e hora ISO 8601 ou `null` | — (só saída) | | Momento do cadastro, no horário do banco (UTC) |

Nos campos `in_*`, `null` significa "não informado". Atenção às colunas `_inexistente`: o valor `true`
indica **ausência** do recurso.

---

## Endpoints

### GET /

Versão da API.

**Resposta `200`:**
```json
{ "versao": "0.0.1" }
```

---

### GET /health

Verificação de saúde da aplicação. Não acessa o banco: responde mesmo com o banco fora do ar.

**Resposta `200`:**
```json
{ "health": "ok" }
```

---

### GET /instituicoesensino

Lista paginada das instituições ativas, ordenada por `id`.

**Parâmetros de query:**

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | inteiro | não | `1` | Ver [Paginação](#paginação) |
| `per_page` | inteiro | não | `10` | Ver [Paginação](#paginação) |
| `nu_ano_censo` | inteiro | não | todos os anos | Filtra pelo ano do censo |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/instituicoesensino?nu_ano_censo=2025&page=1&per_page=10"
```

**Resposta `200`:**
```json
{
  "data": [
    {
      "no_entidade": "IFPB - CAMPUS JOAO PESSOA",
      "co_entidade": "25096850",
      "...": "demais campos da instituição",
      "id": 764892,
      "created": "2026-12-19T01:13:24.868131"
    }
  ],
  "pagination": { "page": 1, "per_page": 10, "total": 178766, "total_pages": 17877 }
}
```

Cada item de `data` tem todos os [campos da instituição](#instituição-de-ensino--campos).

**Erros:** `400` (paginação ou `nu_ano_censo` inválidos), `500`.

---

### POST /instituicoesensino

Cadastra uma instituição.

**Corpo:** os [campos da instituição](#instituição-de-ensino--campos), exceto `id` e `created`. Os campos
`in_*` são opcionais; os não enviados ficam `null`.

**Exemplo:**
```bash
curl -X POST "http://127.0.0.1:8000/v1/instituicoesensino" \
  -H "Content-Type: application/json" \
  -d '{
    "no_entidade": "ESCOLA EXEMPLO",
    "co_entidade": "99999999",
    "no_uf": "Paraíba",
    "sg_uf": "PB",
    "co_uf": 25,
    "no_municipio": "João Pessoa",
    "co_municipio": 2507507,
    "nu_ano_censo": 2025,
    "qt_mat_bas": 120,
    "qt_mat_inf": 0,
    "qt_mat_fund": 120,
    "qt_mat_med": 0,
    "qt_mat_prof": 0,
    "qt_mat_eja": 0,
    "qt_mat_esp": 3,
    "in_internet": true,
    "in_biblioteca": false
  }'
```

**Resposta `201`:** a instituição criada, com todos os campos (inclusive `id` e `created`).

**Erros:**

| Status | Quando |
|---|---|
| `400` | Corpo inválido: campo obrigatório ausente, tipo errado, regra violada ou campo desconhecido |
| `409` | Já existe instituição ativa com o mesmo `co_entidade` e `nu_ano_censo` |
| `500` | Falha de acesso ao banco |

---

### GET /instituicoesensino/{id}

Busca uma instituição ativa.

**Parâmetros de rota:**

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `id` | inteiro | `id` da instituição (escola em um ano) |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/instituicoesensino/764892"
```

**Resposta `200`:**
```json
{
  "no_entidade": "IFPB - CAMPUS JOAO PESSOA",
  "co_entidade": "25096850",
  "no_uf": "Paraíba",
  "sg_uf": "PB",
  "co_uf": 25,
  "no_municipio": "João Pessoa",
  "co_municipio": 2507507,
  "nu_ano_censo": 2025,
  "qt_mat_bas": 1971,
  "qt_mat_inf": 0,
  "qt_mat_fund": 0,
  "qt_mat_med": 1050,
  "qt_mat_prof": 1971,
  "qt_mat_eja": 72,
  "qt_mat_esp": 85,
  "in_internet": true,
  "in_biblioteca": true,
  "in_laboratorio_informatica": true,
  "in_quadra_esportes": true,
  "in_acessibilidade_inexistente": false,
  "in_agua_potavel": true,
  "in_esgoto_inexistente": false,
  "id": 764892,
  "created": "2026-12-19T01:13:24.868131"
}
```

**Erros:** `404` (não existe, foi removida ou `id` não numérico), `500`.

---

### PUT /instituicoesensino/{id}

Atualiza uma instituição ativa.

**Parâmetros de rota:** `id` (inteiro).

**Corpo:** os mesmos campos do POST.

- Os campos obrigatórios precisam ser enviados sempre e substituem os valores atuais.
- Os campos `in_*` são **parciais**: o que não for enviado **mantém o valor atual**. Para apagar um valor,
  envie `null`.

**Exemplo** (altera os campos obrigatórios e só `in_internet`; os outros `in_*` continuam como estavam):
```bash
curl -X PUT "http://127.0.0.1:8000/v1/instituicoesensino/893247" \
  -H "Content-Type: application/json" \
  -d '{
    "no_entidade": "ESCOLA EXEMPLO ALTERADA",
    "co_entidade": "99999999",
    "no_uf": "Paraíba",
    "sg_uf": "PB",
    "co_uf": 25,
    "no_municipio": "João Pessoa",
    "co_municipio": 2507507,
    "nu_ano_censo": 2025,
    "qt_mat_bas": 130,
    "qt_mat_inf": 0,
    "qt_mat_fund": 130,
    "qt_mat_med": 0,
    "qt_mat_prof": 0,
    "qt_mat_eja": 0,
    "qt_mat_esp": 3,
    "in_internet": false
  }'
```

**Resposta `200`:** a instituição atualizada, com todos os campos.

**Erros:**

| Status | Quando |
|---|---|
| `400` | Corpo inválido |
| `404` | Instituição não existe, foi removida ou `id` não numérico |
| `409` | A alteração de `co_entidade` ou `nu_ano_censo` colide com outra instituição ativa |
| `500` | Falha de acesso ao banco |

---

### DELETE /instituicoesensino/{id}

Remove uma instituição (remoção lógica, ver [Remoção lógica](#remoção-lógica)).

**Parâmetros de rota:** `id` (inteiro).

**Exemplo:**
```bash
curl -X DELETE "http://127.0.0.1:8000/v1/instituicoesensino/893247"
```

**Resposta `204`:** sem corpo.

**Erros:** `404` (não existe, já foi removida ou `id` não numérico), `500`.

---

### GET /instituicoesensino/{id}/cursos

Cursos técnicos oferecidos pela instituição **no ano dela**, ordenados pelo nome do curso.

Só há cursos para os anos de **2023 a 2025**: os microdados de 2021 e 2022 não trazem o suplemento de
cursos técnicos, e as escolas desses anos sempre devolvem `[]`.

**Parâmetros de rota:** `id` (inteiro).

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/instituicoesensino/764892/cursos"
```

**Resposta `200`:** uma lista (vazia se a instituição não oferece cursos técnicos).
```json
[
  {
    "id": 58143,
    "co_curso": 4053,
    "no_curso": "Contabilidade",
    "co_area": 4000,
    "no_area": "Gestão e negócios",
    "ano_censo": 2025,
    "quantidade_cursos": 1,
    "quantidade_matriculas": 84
  },
  {
    "id": 58138,
    "co_curso": 1005,
    "no_curso": "Controle Ambiental",
    "co_area": 1000,
    "no_area": "Ambiente e saúde",
    "ano_censo": 2025,
    "quantidade_cursos": 1,
    "quantidade_matriculas": 163
  }
]
```

| Campo | Tipo | Descrição |
|---|---|---|
| `id` | inteiro | Identificador do vínculo instituição × curso |
| `co_curso` | inteiro | Código INEP do curso técnico |
| `no_curso` | texto | Nome do curso |
| `co_area` | inteiro ou `null` | Código do eixo tecnológico (área) |
| `no_area` | texto ou `null` | Nome do eixo tecnológico |
| `ano_censo` | inteiro | Ano do censo |
| `quantidade_cursos` | inteiro ou `null` | Quantidade de cursos ofertados |
| `quantidade_matriculas` | inteiro ou `null` | Matrículas no curso |

**Erros:** `404` (instituição não existe, foi removida ou `id` não numérico), `500`.

---

### GET /instituicoesensino/indicadores

Conta quantas instituições ativas possuem cada item de infraestrutura, no país inteiro ou em uma UF, em um
ano do censo.

**Parâmetros de query:**

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `co_uf` | inteiro | não | todo o país | Código IBGE da UF (por exemplo, `25` para a Paraíba) |
| `nu_ano_censo` | inteiro | não | ano mais recente carregado | Ano do censo |

**Exemplos:**
```bash
# Brasil, ano mais recente
curl "http://127.0.0.1:8000/v1/instituicoesensino/indicadores"

# Paraíba, ano mais recente
curl "http://127.0.0.1:8000/v1/instituicoesensino/indicadores?co_uf=25"

# Paraíba, 2023
curl "http://127.0.0.1:8000/v1/instituicoesensino/indicadores?co_uf=25&nu_ano_censo=2023"
```

**Resposta `200`** (`?co_uf=25`):
```json
{
  "nu_ano_censo": 2025,
  "qt_instituicao_ensino": 4624,
  "qt_internet": 4379,
  "qt_biblioteca": 1502,
  "qt_lab_informatica": 866,
  "qt_quadra_esportes": 1164,
  "qt_acessibilidade": 3785,
  "qt_agua_potavel": 4595,
  "qt_esgoto": 4584
}
```

| Campo | Tipo | Como é calculado |
|---|---|---|
| `nu_ano_censo` | inteiro | Ano usado no cálculo |
| `qt_instituicao_ensino` | inteiro | Total de instituições ativas no recorte |
| `qt_internet` | inteiro | Instituições com `in_internet = true` |
| `qt_biblioteca` | inteiro | Instituições com `in_biblioteca = true` |
| `qt_lab_informatica` | inteiro | Instituições com `in_laboratorio_informatica = true` |
| `qt_quadra_esportes` | inteiro | Instituições com `in_quadra_esportes = true` |
| `qt_acessibilidade` | inteiro | Instituições com `in_acessibilidade_inexistente = false` (possuem acessibilidade) |
| `qt_agua_potavel` | inteiro | Instituições com `in_agua_potavel = true` |
| `qt_esgoto` | inteiro | Instituições com `in_esgoto_inexistente = false` (possuem esgoto) |

Instituições com o indicador `null` (não informado) não entram na contagem daquele indicador, mas
entram em `qt_instituicao_ensino`.

**Erros:**

| Status | Quando |
|---|---|
| `400` | `co_uf` ou `nu_ano_censo` não numéricos |
| `404` | UF não existe (`UF {co_uf} não encontrada`) ou ano sem dados (`Ano do censo {ano} não encontrado`) |
| `500` | Falha de acesso ao banco |

---

### GET /municipios/resumo

Lista paginada de **todos os municípios do Brasil** (5.571), ordenada pelo código IBGE, com o total de
instituições e de matrículas de cada um no ano do censo. Municípios sem instituição aparecem com zero.

**Parâmetros de query:**

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | inteiro | não | `1` | Ver [Paginação](#paginação) |
| `per_page` | inteiro | não | `10` | Ver [Paginação](#paginação) |
| `nu_ano_censo` | inteiro | não | ano mais recente carregado | Ano do censo |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/municipios/resumo?nu_ano_censo=2024&per_page=2"
```

**Resposta `200`:**
```json
{
  "nu_ano_censo": 2024,
  "data": [
    {
      "co_municipio": 1100015,
      "no_municipio": "Alta Floresta D'Oeste",
      "co_uf": 11,
      "no_uf": "Rondônia",
      "qt_instituicao_ensino": 27,
      "qt_matricula": 5071
    },
    {
      "co_municipio": 1100023,
      "no_municipio": "Ariquemes",
      "co_uf": 11,
      "no_uf": "Rondônia",
      "qt_instituicao_ensino": 52,
      "qt_matricula": 23098
    }
  ],
  "pagination": { "page": 1, "per_page": 2, "total": 5571, "total_pages": 2786 }
}
```

| Campo | Tipo | Descrição |
|---|---|---|
| `nu_ano_censo` | inteiro | Ano usado no cálculo |
| `data[].co_municipio` | inteiro | Código IBGE do município |
| `data[].no_municipio` | texto | Nome do município |
| `data[].co_uf` | inteiro | Código IBGE da UF |
| `data[].no_uf` | texto | Nome da UF |
| `data[].qt_instituicao_ensino` | inteiro | Instituições ativas no município, no ano |
| `data[].qt_matricula` | inteiro | Soma de `qt_mat_bas` dessas instituições |
| `pagination` | objeto | Ver [Paginação](#paginação) |

**Erros:**

| Status | Quando |
|---|---|
| `400` | Paginação ou `nu_ano_censo` inválidos |
| `404` | Ano sem dados (`Ano do censo {ano} não encontrado`) |
| `500` | Falha de acesso ao banco |

---

### GET /ufs

Lista das **27 Unidades da Federação**, ordenada pelo nome. Sem paginação.

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/ufs"
```

**Resposta `200`:**
```json
[
  { "co_uf": 12, "no_uf": "Acre" },
  { "co_uf": 27, "no_uf": "Alagoas" }
]
```

| Campo | Tipo | Descrição |
|---|---|---|
| `co_uf` | inteiro | Código IBGE da UF (2 dígitos) |
| `no_uf` | texto | Nome da UF |

**Erros:**

| Status | Quando |
|---|---|
| `500` | Falha de acesso ao banco |

---

### GET /ufs/{co_uf}/municipio

Lista dos municípios de uma UF, ordenada pelo nome. Sem paginação (a UF com mais municípios, MG, tem 853).

**Parâmetros de caminho:**

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `co_uf` | inteiro | Código IBGE da UF |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/ufs/25/municipio"
```

**Resposta `200`:**
```json
[
  { "co_municipio": 2500205, "no_municipio": "Aguiar", "co_uf": 25 },
  { "co_municipio": 2500304, "no_municipio": "Alagoa Grande", "co_uf": 25 }
]
```

| Campo | Tipo | Descrição |
|---|---|---|
| `co_municipio` | inteiro | Código IBGE do município (7 dígitos) |
| `no_municipio` | texto | Nome do município |
| `co_uf` | inteiro | Código IBGE da UF |

**Erros:**

| Status | Quando |
|---|---|
| `404` | UF inexistente (`UF {co_uf} não encontrada`) ou `co_uf` não numérico (`Recurso não encontrado`) |
| `500` | Falha de acesso ao banco |

---

### GET /municipios

Lista paginada dos **municípios do Brasil** (5.571), ordenada pelo código IBGE, com filtro opcional por UF.

**Parâmetros de query:**

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `page` | inteiro | não | `1` | Ver [Paginação](#paginação) |
| `per_page` | inteiro | não | `10` | Ver [Paginação](#paginação) |
| `co_uf` | inteiro | não | todo o país | Código IBGE da UF |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/municipios?co_uf=25&per_page=2"
```

**Resposta `200`:**
```json
{
  "data": [
    { "co_municipio": 2500106, "no_municipio": "Água Branca", "co_uf": 25 },
    { "co_municipio": 2500205, "no_municipio": "Aguiar", "co_uf": 25 }
  ],
  "pagination": { "page": 1, "per_page": 2, "total": 223, "total_pages": 112 }
}
```

Uma UF inexistente em `co_uf` devolve `data: []` e `total: 0`, sem erro.

**Erros:**

| Status | Quando |
|---|---|
| `400` | Paginação ou `co_uf` inválidos |
| `500` | Falha de acesso ao banco |

---

## Indicadores assíncronos (com polling)

O cálculo de indicadores também pode ser feito **sem prender o cliente na conexão HTTP**:

1. O cliente pede o cálculo em `/indicadores/polling` e recebe **na hora** um `202` com o `task_id`.
2. O servidor calcula em segundo plano.
3. O cliente consulta `/indicadores/{task_id}/status` de tempos em tempos (polling), até o status ser
   `concluida` ou `erro`.
4. O cliente busca o valor em `/indicadores/{task_id}/resultado`.

O endpoint síncrono `GET /indicadores` continua funcionando como antes.

```
Cliente                                              API
  │  GET /indicadores/polling?co_uf=25               │
  │ ───────────────────────────────────────────────▶ │  cria a tarefa e agenda o cálculo
  │ ◀─────────────────────────────────────────────── │  202 + task_id (a conexão fecha na hora)
  │                                                  │  … calcula em segundo plano …
  │  GET /indicadores/{task_id}/status  (a cada ~1 s)│
  │ ───────────────────────────────────────────────▶ │  "pendente" → "processando" → "concluida"
  │  GET /indicadores/{task_id}/resultado            │
  │ ───────────────────────────────────────────────▶ │  200 com os indicadores
```

### Estados da tarefa

| `status` | Significado | `/resultado` devolve |
|---|---|---|
| `pendente` | Criada, aguardando início | `409` |
| `processando` | Cálculo em andamento | `409` |
| `concluida` | Cálculo terminou com sucesso | `200` com os indicadores |
| `erro` | Cálculo falhou | o erro da tarefa (`404` ou `500`) |

`concluida` e `erro` são estados finais: o cliente pode parar o polling.

### Limites (exemplo didático)

- **Um processo só.** As tarefas ficam na memória do servidor. Funciona com o padrão do `fastapi dev` e do
  `fastapi run` (um worker). Com `--workers 2` ou mais, o status pode cair em outro processo e devolver
  `404`.
- **Não sobrevivem a reinício.** Reiniciar o servidor, inclusive o reload automático do `fastapi dev` ao
  salvar um arquivo, apaga as tarefas.
- **Expiram.** Tarefas terminadas são descartadas 10 minutos depois de concluídas; depois disso, o `task_id`
  devolve `404`.
- **Sem limite de tarefas simultâneas.** Cada tarefa faz uma consulta ao banco em uma thread do servidor.

Em produção, o estado das tarefas iria para o banco (ou Redis) e o processamento para uma fila com workers
separados.

### Configuração

| Variável (`.env`) | Padrão | Descrição |
|---|---|---|
| `INDICADORES_ATRASO_SEGUNDOS` | `0` | Atraso artificial no cálculo assíncrono, só para demonstrar o polling (a consulta real leva menos de 1 s). Não afeta o endpoint síncrono. |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Origens autorizadas a chamar a API pelo navegador (por exemplo, um app React), separadas por vírgula. O cabeçalho `Location` fica legível pelo JavaScript. |

---

### GET /instituicoesensino/indicadores/polling

Cria uma tarefa de cálculo dos indicadores e responde imediatamente, sem esperar o cálculo.

**Parâmetros de query:** os mesmos do [endpoint síncrono](#get-instituicoesensinoindicadores).

| Parâmetro | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `co_uf` | inteiro | não | todo o país | Código IBGE da UF |
| `nu_ano_censo` | inteiro | não | ano mais recente carregado | Ano do censo |

**Exemplo:**
```bash
curl -i "http://127.0.0.1:8000/v1/instituicoesensino/indicadores/polling?co_uf=25&nu_ano_censo=2023"
```

**Resposta `202 Accepted`**, com o cabeçalho
`Location: /v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/status`:
```json
{
  "task_id": "8c110ccbce07410891fb3b202daf2217",
  "status": "pendente",
  "parametros": { "co_uf": 25, "nu_ano_censo": 2023 },
  "criada_em": "2026-12-19T01:54:45.474579Z",
  "iniciada_em": null,
  "concluida_em": null,
  "erro": null,
  "links": {
    "status": "/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/status",
    "resultado": "/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/resultado"
  }
}
```

| Campo | Tipo | Descrição |
|---|---|---|
| `task_id` | texto | Identificador da tarefa (32 caracteres hexadecimais) |
| `status` | texto | `pendente`, `processando`, `concluida` ou `erro` |
| `parametros` | objeto | `co_uf` e `nu_ano_censo` como foram pedidos (`null` quando omitidos) |
| `criada_em` | data e hora ISO 8601 (UTC) | Criação da tarefa |
| `iniciada_em` | data e hora ISO 8601 (UTC) ou `null` | Início do cálculo |
| `concluida_em` | data e hora ISO 8601 (UTC) ou `null` | Fim do cálculo (com sucesso ou erro) |
| `erro` | objeto ou `null` | Só no status `erro`: `{"status_code": 404, "mensagem": "UF 99 não encontrada"}` |
| `links.status` | texto | Caminho para consultar o andamento |
| `links.resultado` | texto | Caminho para buscar o resultado |

A UF e o ano **não são validados na criação**, só durante o cálculo: um `co_uf` inexistente gera uma
tarefa que termina com `status: "erro"`.

**Erros:** `400` (`co_uf` ou `nu_ano_censo` não numéricos).

---

### GET /instituicoesensino/indicadores/{task_id}/status

Andamento da tarefa. É a rota consultada no polling; responde na hora, mesmo durante o cálculo.

**Parâmetros de rota:**

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `task_id` | texto | Identificador devolvido na criação |

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/status"
```

**Resposta `200`:** o mesmo formato da criação, com o status atual. Exemplo de tarefa concluída:
```json
{
  "task_id": "8c110ccbce07410891fb3b202daf2217",
  "status": "concluida",
  "parametros": { "co_uf": 25, "nu_ano_censo": 2023 },
  "criada_em": "2026-12-19T01:54:45.474579Z",
  "iniciada_em": "2026-12-19T01:54:45.476259Z",
  "concluida_em": "2026-12-19T01:54:48.824389Z",
  "erro": null,
  "links": {
    "status": "/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/status",
    "resultado": "/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/resultado"
  }
}
```

**Erros:** `404` (`Tarefa não encontrada`: `task_id` desconhecido, expirado ou criado antes de um reinício
do servidor).

---

### GET /instituicoesensino/indicadores/{task_id}/resultado

Resultado da tarefa.

**Parâmetros de rota:** `task_id` (texto).

**Exemplo:**
```bash
curl "http://127.0.0.1:8000/v1/instituicoesensino/indicadores/8c110ccbce07410891fb3b202daf2217/resultado"
```

**Resposta `200`** (tarefa `concluida`): o mesmo JSON do
[endpoint síncrono](#get-instituicoesensinoindicadores).
```json
{
  "nu_ano_censo": 2023,
  "qt_instituicao_ensino": 4660,
  "qt_internet": 4258,
  "qt_biblioteca": 1552,
  "qt_lab_informatica": 944,
  "qt_quadra_esportes": 1134,
  "qt_acessibilidade": 3545,
  "qt_agua_potavel": 4603,
  "qt_esgoto": 4603
}
```

**Resposta `409`** (tarefa `pendente` ou `processando`):
```json
{ "mensagem": "Resultado ainda não disponível", "status": "processando" }
```

**Erros:**

| Status | Quando | `mensagem` |
|---|---|---|
| `404` | `task_id` desconhecido ou expirado | `Tarefa não encontrada` |
| `404` | A tarefa terminou com erro: UF ou ano inexistente | `UF {co_uf} não encontrada` / `Ano do censo {ano} não encontrado` |
| `409` | A tarefa ainda não terminou | `Resultado ainda não disponível` |
| `500` | A tarefa terminou com erro de banco ou erro inesperado | `Problema ao estabelecer a conexão` / `Erro interno ao calcular os indicadores` |

---

### Exemplo de cliente

**Shell:**
```bash
B=http://127.0.0.1:8000/v1/instituicoesensino/indicadores
TID=$(curl -s "$B/polling?co_uf=25" | python3 -c "import sys,json; print(json.load(sys.stdin)['task_id'])")

until curl -s "$B/$TID/status" | grep -qE '"status":"(concluida|erro)"'; do sleep 1; done

curl -s "$B/$TID/resultado"
```

**JavaScript (navegador ou React):**
```js
const API = "http://127.0.0.1:8000";

async function indicadoresComPolling(params = {}, intervaloMs = 1000) {
  const query = new URLSearchParams(params).toString();
  const criacao = await fetch(`${API}/v1/instituicoesensino/indicadores/polling?${query}`);
  if (criacao.status !== 202) throw new Error((await criacao.json()).erro);
  const tarefa = await criacao.json();

  while (true) {
    await new Promise((r) => setTimeout(r, intervaloMs));
    const { status } = await (await fetch(API + tarefa.links.status)).json();
    if (status === "concluida" || status === "erro") break;
  }

  const resposta = await fetch(API + tarefa.links.resultado);
  const corpo = await resposta.json();
  if (!resposta.ok) throw new Error(corpo.mensagem);
  return corpo;
}

// indicadoresComPolling({ co_uf: 25, nu_ano_censo: 2023 }).then(console.log);
```

---

## Dados disponíveis

Carga atual (`uv run init-db ~/Downloads/microdados_censo_escolar_20*.zip`):

| Ano | Instituições | Vínculos instituição × curso |
|---|---|---|
| 2021 | 178.370 | — (sem suplemento de cursos) |
| 2022 | 178.346 | — (sem suplemento de cursos) |
| 2023 | 178.476 | 23.224 |
| 2024 | 179.286 | 27.516 |
| 2025 | 178.766 | 32.136 |

Só entram escolas com matrícula na educação básica (`QT_MAT_BAS > 0`). Também estão carregadas as 27 UFs e
os 5.571 municípios do IBGE, e um catálogo de 205 cursos técnicos.
