# Phase 03 Summary: Eixo 1 — Gargalos Estruturais, Centralidades e Efeito xkcd 2347

**Status:** Concluída e verificada
**Data de execução:** 2026-11-27 (tempo total: 7,26 s)
**Script criado:** `projetoFinal/src/03_centralidades_gargalos.py`
**Requisitos atendidos:** `CENT-01`, `CENT-02`, `CENT-03`

---

## 1. Artefatos Produzidos

| Arquivo | Descrição |
| :--- | :--- |
| `projetoFinal/src/03_centralidades_gargalos.py` | Centralidades direcionadas, alcance transitivo, $k$-cores, Spearman e Índice de Risco Sistêmico |
| `projetoFinal/tabelas/nos_centralidades.csv` | Métricas completas para todos os 1.596 nós em $G_{\text{mand}}$ |
| `projetoFinal/tabelas/top15_centralidades.csv` | Ranking consolidado Top-15 para 7 métricas (In-Degree, Alcance Transitivo, PageRank, HITS Auth/Hub, Betweenness, Risco Sistêmico) |
| `projetoFinal/tabelas/kcore_resumo.csv` | Decomposição núcleo–periferia ($k = 0 \dots 7$) com concentração de downloads e CVEs |
| `projetoFinal/tabelas/dependencias_ocultas_xkcd2347.csv` | Top-25 dependências ocultas ordenadas por fator de amplificação transitiva ($\text{upstream} / k_{\text{in}}$) |
| `projetoFinal/tabelas/correlacoes_spearman.csv` (+ `_pvals.csv`) | Matriz de correlação de Spearman e $p$-valores entre topologia, adoção, manutenção e CVEs |
| `projetoFinal/figuras/fig02_top_centralidades.png` (`.pdf`) | Painel 2×2: Alcance Transitivo (direto vs. oculto), PageRank, Betweenness e $k$-Cores vs. CVEs |
| `projetoFinal/figuras/fig03_mapa_risco_xkcd2347.png` (`.pdf`) | Mapa de risco sistêmico: Downloads (log) × Alcance Transitivo (log), colorido por CVEs |

---

## 2. Principais Resultados Obtidos

### 2.1. Hierarquia de Centralidade e Dependências Ocultas (`CENT-01`)
* **Top 5 por Alcance Transitivo (*Upstream Dependents* em $G_{\text{mand}}$):**
  1. **`typing-extensions`:** **602 dependentes (37,74% de toda a rede)** — 258 diretos + 344 indiretos (também #1 em In-Degree, PageRank = `0,0629` e HITS Authority = `0,0808`).
  2. **`idna`:** **310 dependentes (19,44%)** — apenas 11 diretos e **299 indiretos** (amplificação **28,2×**; 2 CVEs).
  3. **`certifi`:** **269 dependentes (16,87%)** — 36 diretos + 233 indiretos (4 CVEs).
  4. **`urllib3`:** **264 dependentes (16,55%)** — 43 diretos + 221 indiretos (**22 CVEs**, sendo 11 High/Critical).
  5. **`packaging`:** **232 dependentes (14,55%)** — 111 diretos + 121 indiretos.
* **Descoberta Emblemática do "Efeito xkcd 2347" (Dependências Ocultas de Altíssima Amplificação):**
  * **`pycparser`:** apenas **$k_{\text{in}} = 1$** (importado diretamente só por `cffi`) e situado na casca periférica $k = 1$, mas sustenta **195 pacotes (12,23% do ecossistema — amplificação de 195×)** e aparece no **Top 10 PageRank** (`0,0071`)!
  * **`annotated-types`:** apenas **$k_{\text{in}} = 1$**, mas sustenta **129 pacotes (8,09% — amplificação 129×)** via `pydantic`.
  * **`mdurl`:** **$k_{\text{in}} = 1$**, sustenta **58 pacotes (3,64%)** e está há **1.566 dias (~4,3 anos)** sem publicar uma nova versão!
  * **`charset-normalizer`:** apenas **$k_{\text{in}} = 6$**, mas sustenta **230 pacotes (14,42% — amplificação 38,3×)** via `requests`.
* **Bibliotecas-Ponte (Betweenness Direcionada) & HITS Hubs:**
  * Maiores pontes estruturais: `requests` ($3{,}04 \times 10^{-4}$, 8 CVEs), `apache-airflow` ($2{,}75 \times 10^{-4}$, 158 CVEs), `apache-airflow-core` ($2{,}69 \times 10^{-4}$), `pydantic` ($1{,}47 \times 10^{-4}$), `google-auth` ($1{,}43 \times 10^{-4}$), `langchain-core` ($1{,}42 \times 10^{-4}$, 9 CVEs) e `cryptography` ($1{,}37 \times 10^{-4}$, 24 CVEs).
  * Maiores HITS Hubs (integradores/meta-pacotes): `apache-airflow-core`, `prefect`, `google-adk`, `mlflow-skinny`, `sagemaker-core`, `dbt-core`, `litellm`.

### 2.2. Decomposição em $k$-Cores: Concentração Monotônica de Risco no Núcleo (`CENT-02`)
A rede decompõe-se em cascas $k \in \{0, 1, \dots, 7\}$ ($k_{\max} = 7$), revelando uma **escalada monotônica de quase 5× na prevalência de CVEs da periferia ao núcleo**:
* **$k = 1$ (400 nós — 25,1%):** apenas **9,25%** têm CVEs · alcance médio = 3,3 · downloads medianos = 17,6 M/mês.
* **$k = 4$ (166 nós — 10,4%):** **18,67%** têm CVEs · alcance médio = 8,4.
* **$k = 6$ (114 nós — 7,1%):** **28,07%** têm CVEs · alcance médio = 13,8.
* **$k = 7$ (Núcleo Máximo: apenas 93 nós — 5,83% da rede):** **46,24%** têm CVEs (quase metade do núcleo!), alcance médio = **41,8** ($12{,}7\times$ a casca $k=1$) e downloads medianos = **94,5 M/mês** ($5{,}4\times$ a casca $k=1$).

### 2.3. Correlações de Spearman e Índice de Risco Sistêmico (`CENT-03`)
* **Correlações estruturais chave:**
  * `upstream_dependents` $\times$ `downloads_30d`: **$\rho = +0{,}5389$ ($p = 6{,}7 \times 10^{-121}$)** — adoção acompanha centralidade, mas com grande dispersão (onde vivem os gargalos *xkcd 2347*).
  * `upstream_dependents` $\times$ `downstream_deps`: **$\rho = -0{,}2387$ ($p = 4{,}1 \times 10^{-22}$)** — bibliotecas fundacionais tendem a minimizar suas próprias dependências (*layering* arquitetural).
  * `cve_count` $\times$ `k_core`: **$\rho = +0{,}2171$ ($p = 1{,}8 \times 10^{-18}$)** e `cve_count` $\times$ `betweenness`: **$\rho = +0{,}1841$ ($p = 1{,}2 \times 10^{-13}$)**.
  * `cve_count` $\times$ `days_since_last_release`: **$\rho = -0{,}1996$ ($p = 8{,}4 \times 10^{-16}$)** — pacotes com CVEs registradas mantêm maior ritmo de releases (manutenção de segurança ativa e maior escrutínio de auditoria).
* **Top 5 no Índice de Risco Sistêmico Composto ($R^{\text{sys}} = \sqrt{I_v \cdot F_v}$):**
  1. **`urllib3`** ($0{,}6345$ — 16,55% alcance, 22 CVEs, 11 High/Critical)
  2. **`cryptography`** ($0{,}6290$ — 9,66% alcance, 24 CVEs, 14 High/Critical)
  3. **`pillow`** ($0{,}6156$ — 1,50% alcance, 121 CVEs, 85 High/Critical)
  4. **`aiohttp`** ($0{,}6014$ — 2,51% alcance, 64 CVEs, 36 High/Critical)
  5. **`django`** ($0{,}5954$ — 0,82% alcance, 162 CVEs, 85 High/Critical)
  *(Destaque também para **`jinja2`** [#7, 4,39% alcance, 10 CVEs e **632 dias** sem release] e **`pyasn1`** [#10, 5,27% alcance, **9/9 CVEs High/Critical**].)*
