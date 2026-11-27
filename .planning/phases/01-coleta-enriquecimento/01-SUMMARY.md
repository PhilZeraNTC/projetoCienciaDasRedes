# Phase 01 Summary: Coleta, Limpeza, Normalização e Enriquecimento

**Status:** Concluída e verificada
**Data de execução:** 2026-11-27 (`2026-11-27T16:07:42Z`, duração total: 43,68 s)
**Script executado:** `projetoFinal/src/01_coleta_enriquecimento.py` (via `.venv/bin/python`)
**Requisitos atendidos:** `DATA-01`, `DATA-02`, `DATA-03`, `DATA-04`, `DATA-05`

---

## 1. Artefatos Produzidos

| Arquivo | Descrição | Tamanho / Registros |
| :--- | :--- | :--- |
| `projetoFinal/src/01_coleta_enriquecimento.py` | Pipeline assíncrono completo (BigQuery + PyPI JSON + OSV.dev) | Script reprodutível |
| `projetoFinal/dados/rede_pypi.graphml` | Grafo direcionado atribuído ($G_{\text{full}}$ com flag `is_mandatory`) | 1.596 nós / 8.877 arestas |
| `projetoFinal/dados/nos.csv` | Tabela de atributos multidimensionais dos nós | 1.596 linhas × 18 colunas |
| `projetoFinal/dados/arestas.csv` | Tabela de arestas com regimes PEP 508 | 8.877 linhas × 7 colunas |
| `projetoFinal/dados/osv_vulns.csv` | Histórico deduplicado de vulnerabilidades + janelas temporais | 2.591 vulnerabilidades únicas |
| `projetoFinal/dados/resumo_coleta.json` | Sumário estruturado em JSON da execução | Metadados + verificações |
| `projetoFinal/dados/cache_pypi_compact.json` | Cache compacto local do PyPI (inclui mapa `{versão: data}`) | Reexecução offline instantânea |

---

## 2. Principais Números Reais Obtidos

### 2.1. Fechamento Transitivo e Dimensão da Rede
* **Seeds selecionados (BigQuery Top PyPI):** 1.500 pacotes canônicos (a partir do dump de 15.000 pacotes).
* **Fechamento transitivo obrigatório (5 ondas BFS):** Wave 1 (+76) → Wave 2 (+12) → Wave 3 (+7) → Wave 4 (+1) → Wave 5 (+0).
* **Total de nós válidos ($|\mathcal{V}|$):** **1.596 nós** (1.500 seeds + 96 descobertos no fechamento; **0 pacotes 404/ausentes**).
* **Arestas:**
  * Subgrafo obrigatório ($G_{\text{mand}}$): **3.945 arestas** (0 dependências obrigatórias perdidas).
  * Arestas opcionais internas (`extra` entre nós de $\mathcal{V}$): **4.932 arestas** (5.722 extras apontando para pacotes fora de $\mathcal{V}$ foram excluídos para manter $\mathcal{V}$ idêntico entre $G_{\text{mand}}$ e $G_{\text{full}}$).
  * Grafo completo ($G_{\text{full}}$): **8.877 arestas**.

### 2.2. Regimes de Acoplamento Temporal (PEP 508)
Entre as **3.945 arestas obrigatórias**:
* **`unpinned` (sem teto superior — queda instantânea $t = 0$):** **2.497 arestas (63,3%)**
* **`capped` (faixa com teto — amortecedor de *major*, instantâneo em *minor/patch*):** **1.268 arestas (32,1%)**
* **`pinned` (versão cravada — fusível temporal):** **180 arestas (4,6%)**

Entre as arestas opcionais internas:
* **`extra` (condicional/opcional):** **4.932 arestas**

> **Achado preliminar de alto impacto:** Quase dois terços (63,3%) das dependências obrigatórias no núcleo do PyPI não possuem limite superior de versão (`unpinned`), e apenas 4,6% travam a versão (`pinned`).

### 2.3. Enriquecimento Multidimensional dos Nós
* **Cadência Empírica de Releases:** **99,62%** de cobertura real (1.590/1.596 nós com $\ge 2$ releases).
  * Quantis de `median_release_interval_days`: P10 = **4,2 dias**, P25 = **10,8 dias**, Mediana = **30,9 dias**, P75 = **84,2 dias**, P90 = **186,1 dias**.
* **Licenças (via `license_expression` PEP 639 + `classifiers` + `license`):** **96,3%** classificadas!
  * `permissive`: **1.464** (91,7%) | `copyleft`: **73** (4,6%) | `other_unknown`: **59** (3,7%).
* **Domínios Funcionais:** **79,3%** classificados em 5 domínios:
  * `system_utils`: 440 (27,6%) | `data_science_ai`: 231 (14,5%) | `cloud_devops`: 219 (13,7%) | `dev_testing`: 198 (12,4%) | `web_http`: 178 (11,2%) | `other_unknown`: 330 (20,7%).
* **Segurança (OSV.dev):**
  * **276 pacotes (17,3%)** possuem vulnerabilidades registradas.
  * **4.848 registros brutos** deduplicados por componente conexo de aliases para **2.591 vulnerabilidades únicas** (remoção de **2.257 duplicatas** PYSEC/GHSA do mesmo CVE).
  * Severidade (98,9% rotuladas): `CRITICAL` = 244, `HIGH` = 1.117, `MODERATE` = 1.023, `LOW` = 176, `NONE` = 3, `UNKNOWN` = 28.
  * **Janelas históricas reais:**
    * Vulnerabilidades com versão de introdução explícita (`introduced != "0"`, $n = 563$): mediana de **491,0 dias** (~16 meses; IQR: 166,5–1.119,5 dias).
    * Todas com data válida incluindo bugs de origem (`introduced == "0"`, $n = 2.425$): mediana de **1.974,0 dias**.
    * `disclosure_to_fix_days` ($n = 2.436$): mediana **-8,0 dias** (90,0% corrigidas antes da divulgação pública; 10,0% públicas antes do patch).

### 2.4. Prévia dos Top 10 por *In-Degree* em $G_{\text{mand}}$
1. `typing-extensions` (258) · 2. `packaging` (111) · 3. `requests` (102) · 4. `pydantic` (90) · 5. `protobuf` (80) · 6. `numpy` (77) · 7. `opentelemetry-api` (67) · 8. `pyyaml` (66) · 9. `google-auth` (57) · 10. `python-dateutil` (52).

---

## 3. Decisões e Notas Técnicas para Fases Seguintes
1. **PEP 639 (`license_expression`):** Muitos pacotes modernos (`pyarrow`, `zipp`, `tenacity`) migraram da chave legada `info.license` para `info.license_expression`. A leitura priorizada elevou a cobertura de licenças de ~30% para **96,3%**.
2. **OSV `introduced == "0"` vs. explícito:** Na Fase 4 (`TEMP-04`), reportar **separadamente** as janelas de exposição para vulnerabilidades com versão de introdução explícita ($n=563$, mediana 491 dias) e o conjunto completo incluindo `introduced == "0"`, evitando superestimar o tempo de vida médio de bugs recentes.
3. **Deduplicação de aliases OSV:** Foi essencial para *Corretude* — sem ela, a contagem de CVEs seria inflada em +87% por registros espelhados PYSEC/GHSA.
