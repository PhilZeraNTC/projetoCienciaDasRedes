# Phase 01 Plan: Coleta, Limpeza, Normalização e Enriquecimento da Rede PyPI

**Fase:** 1 de 6
**Requisitos:** `DATA-01`, `DATA-02`, `DATA-03`, `DATA-04`, `DATA-05`
**Script alvo:** `projetoFinal/src/01_coleta_enriquecimento.py`
**Interpretador:** `.venv/bin/python`

---

## 1. Objetivo
Construir e congelar localmente o grafo direcionado de dependências do PyPI a partir dos **top 1.500 pacotes mais baixados** (BigQuery dump) + **fechamento transitivo das dependências obrigatórias**, garantindo normalização **PEP 503**, parsing estruturado de restrições de versão **PEP 508** e enriquecimento completo com histórico de releases (cadência empírica) e vulnerabilidades **OSV.dev**.

## 2. Arquitetura do Script (`01_coleta_enriquecimento.py`)

### Tarefa 1.1 — Coleta de Seeds e Mapa de Downloads (`DATA-01`)
* Baixar `https://raw.githubusercontent.com/hugovk/top-pypi-packages/master/top-pypi-packages-30-days.min.json`.
* Salvar mapa completo de downloads (todos os 15.000 pacotes, normalizados via PEP 503) para enriquecer também pacotes descobertos via fechamento transitivo.
* Selecionar os top `1500` pacotes como fila inicial de seeds (`is_seed = True`).

### Tarefa 1.2 — Coleta Concorrente da API Oficial do PyPI + Fechamento Transitivo (`DATA-01`, `DATA-02`, `DATA-03`, `DATA-04`)
* Usar `httpx.AsyncClient` com semáforo de concorrência controlada (ex.: 20–25 conexões simultâneas, retry com backoff exponencial em 429/5xx, timeout 15s) e **cache JSON local** em `projetoFinal/dados/cache_pypi/` (ou arquivo consolidado) para evitar refazer requisições em caso de interrupção.
* **Normalização PEP 503:** função `canon(name) = re.sub(r"[-_.]+", "-", name).lower().strip()` aplicada a todos os nomes de nós e alvos de dependência.
* **Fechamento transitivo (BFS iterativo):**
  * Para cada pacote na fila, consultar `https://pypi.org/pypi/{pkg}/json`.
  * Parsear cada entrada de `info["requires_dist"]` via `packaging.requirements.Requirement`.
  * Classificar cada aresta $(u \to v)$ em `coupling_regime`:
    * `extra`: se `req.marker` contém `extra` (`is_mandatory = False`);
    * `pinned`: se obrigatória e possui operador `==` (sem wildcard `*`) ou `===`, ou operador `~=` com 3 componentes (`~=X.Y.Z`) ou faixa superior estrita no mesmo minor (`>=X.Y.a,<X.(Y+1)` onde o teto trava no patch/minor);
    * `capped`: se obrigatória, não `pinned`, e possui qualquer teto superior (`<`, `<=`, `~=X.Y` ou `==X.*`);
    * `unpinned`: se obrigatória e **não possui teto superior** (sem especificador ou apenas `>=`, `>`, `!=`).
  * Se `is_mandatory == True` e `target` ainda não foi visitado (e `target != source`), enfileirar `target` para fechamento transitivo completo (limitado por sanidade a pacotes existentes no PyPI; registrar estatísticas de pacotes 404/inexistentes se houver).
* **Extração de metadados temporais e categóricos do nó:**
  * `releases`: coletar para cada versão não-yanked a data mínima `upload_time_iso_8601`. Ordenar cronologicamente, deduzir:
    * `first_release_date`, `last_release_date`, `age_days`, `days_since_last_release`, `total_releases`, `releases_last_2y`;
    * Intervalos consecutivos $\Delta t_i = t_i - t_{i-1}$ (filtrando micro-reuploads $< 0.1$ dia ou deduplicando por dia para não distorcer a mediana com múltiplos wheels da mesma release; usando janela dos últimos 3 anos quando houver $\ge 3$ releases recentes, senão todo o histórico; fallback documentado para pacotes com apenas 1 release = mediana global ou `age_days` com flag `has_empirical_cadence`).
  * `license_group`: classificar a partir de `license_expression`, `classifiers` (`License :: ...`) e `license` em `permissive` (MIT, Apache, BSD, ISC, PSF, ZPL, Unlicense), `copyleft` (GPL, LGPL, AGPL, MPL, EUPL) ou `other_unknown`.
  * `domain`: classificar a partir de `classifiers` (`Topic :: ...`) + heurística complementar de palavras-chave no `summary` quando `Topic` estiver ausente, em 6 categorias limpas: `data_science_ai`, `web_http`, `cloud_devops`, `dev_testing`, `system_utils`, `other_unknown`.

### Tarefa 1.3 — Enriquecimento de Segurança e Janelas Históricas via OSV.dev (`DATA-05`)
* Consultar `POST https://api.osv.dev/v1/querybatch` em lotes de 500 pacotes para identificar todos os nós da rede que possuem vulnerabilidades.
* Para os pacotes com `len(vulns) > 0`, consultar `POST https://api.osv.dev/v1/query` (concorrente via `httpx`) para obter os detalhes completos de cada vulnerabilidade:
  * `vuln_id`, `published_date`, `modified_date`, `severity_label`, `cvss_score`;
  * `introduced_version` e `fixed_version` (de `affected[].ranges[].events` onde `type == "ECOSYSTEM"`).
* Cruzar `introduced_version` e `fixed_version` com o dicionário `releases` já coletado do PyPI para calcular `introduced_date`, `fixed_date` e `exposure_days = (fixed_date - introduced_date).days` (e também `disclosure_to_fix_days = (fixed_date - published_date).days`).

### Tarefa 1.4 — Consolidação e Exportação
* Montar `nx.DiGraph()` com todos os nós validados (descartar nós "fantasma" que retornaram 404 na API do PyPI, registrando quantos foram removidos).
* Garantir tipos compatíveis com GraphML (sem `None` ou listas — converter ausências para `""` ou `-1.0`).
* Salvar em:
  * `projetoFinal/dados/rede_pypi.graphml`
  * `projetoFinal/dados/nos.csv`
  * `projetoFinal/dados/arestas.csv`
  * `projetoFinal/dados/osv_vulns.csv`
  * `projetoFinal/dados/resumo_coleta.json`

## 3. Critérios de Verificação (`01-VERIFICATION.md`)
Executar validação automatizada pós-coleta conferindo:
1. `len(G.nodes) >= 1500` e fechamento transitivo completo de $G_{\text{mand}}$ (nenhuma aresta obrigatória aponta para nó sem metadados coletados).
2. Zero duplicidades PEP 503 (`len(set(canon(n) for n in G.nodes)) == len(G.nodes)`).
3. Zero auto-laços (`nx.number_of_selfloops(G) == 0`).
4. 100% das arestas com `coupling_regime` em `{"unpinned", "capped", "pinned", "extra"}`.
5. Percentual de cobertura de `median_release_interval_days`, `license_group`, `domain` e `osv_vulns.csv` auditado e documentado no `01-SUMMARY.md`.
6. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` (`DATA-01..05`).
