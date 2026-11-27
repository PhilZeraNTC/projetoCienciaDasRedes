# Phase 02 Summary: Caracterização Topológica e Modelos Nulos

**Status:** Concluída e verificada
**Data de execução:** 2026-11-27 (tempo total: 19,80 s com `scipy.sparse.csgraph`)
**Scripts criados:** `projetoFinal/src/estilo_figuras.py` e `projetoFinal/src/02_analise_topologica.py`
**Requisitos atendidos:** `TOPO-01`, `TOPO-02`, `TOPO-03`

---

## 1. Artefatos Produzidos

| Arquivo | Descrição |
| :--- | :--- |
| `projetoFinal/src/estilo_figuras.py` | Módulo compartilhado de estilo visual (paleta acessível, PNG 300 DPI + PDF vetorial) |
| `projetoFinal/src/02_analise_topologica.py` | Métricas topológicas globais, MLE Clauset–Shalizi–Newman, modelos nulos ER e Configuration |
| `projetoFinal/tabelas/metricas_topologicas.csv` | Comparação estrutural completa entre $G_{\text{mand}}$ e $G_{\text{full}}$ |
| `projetoFinal/tabelas/ajuste_lei_potencia.csv` | Parâmetros MLE ($\hat{\gamma}, x_{\min}$, KS) e testes de Vuong (vs. Exponencial e Log-Normal) |
| `projetoFinal/tabelas/comparacao_modelos_nulos.csv` | Empírico vs. 20 realizações Erdős–Rényi e 20 Configuration Model direcionado (Maslov–Sneppen) |
| `projetoFinal/tabelas/ciclos_e_cadeia_longa.json` | SCCs não-triviais (dependências circulares) e caminho máximo no DAG condensado |
| `projetoFinal/figuras/fig01_distribuicao_graus_ccdf.png` (`.pdf`) | CCDF log-log de $k_{\text{in}}$ e $k_{\text{out}}$ com ajuste MLE e anotação dos top 3 pacotes |

---

## 2. Principais Resultados Obtidos

### 2.1. Propriedades Globais: $G_{\text{mand}}$ vs. $G_{\text{full}}$

| Propriedade | $G_{\text{mand}}$ (Obrigatórias) | $G_{\text{full}}$ (Obrig. + Extras) |
| :--- | :---: | :---: |
| Nós ($|\mathcal{V}|$) / Arestas ($|\mathcal{E}|$) | 1.596 / 3.945 | 1.596 / 8.877 |
| Densidade / Grau Médio Direcionado | 0,00155 / 2,47 | 0,00349 / 5,56 |
| $k_{\text{in}}$: Mediana / P90 / Máx / Gini | 1 / 4 / 258 / **0,8025** | 1 / 10 / 330 / 0,7554 |
| $k_{\text{out}}$: Mediana / P90 / Máx / Gini | 1 / 6 / 65 / 0,6798 | 2 / 14 / 155 / 0,6705 |
| Nós Base ($k_{\text{out}} = 0$) / Nós Topo ($k_{\text{in}} = 0$) | 599 (37,5%) / 663 (41,5%) | 405 (25,4%) / 281 (17,6%) |
| Nós Isolados | 188 (11,8%) | 53 (3,3%) |
| Maior Comp. Fracamente Conexo (LWCC) | **1.374 (86,09%)** | **1.539 (96,43%)** |
| Dependências Circulares (SCCs $> 1$) | **3 SCCs (13 nós = 0,81%)** | **9 SCCs (415 nós = 26,0%)** |
| Profundidade Máxima da Cadeia (DAG condensado) | **11 saltos** (12 pacotes) | 15 saltos |
| Caminho Médio / Diâmetro (LWCC não-direcionado) | **3,85** / 12 | 3,19 / 8 |
| Caminho Médio Direcionado (pares alcançáveis) | **2,04** (11.841 pares) | 5,80 (680.945 pares) |
| Clusterização Média / Transitividade | **0,1673** / **0,0473** | 0,2333 / 0,0736 |
| Assortatividade de Grau (não-dir. / `out-in`) | **-0,1366** / **-0,1161** | -0,1639 / -0,1532 |

### 2.2. Dependências Circulares e Cadeia Mais Longa ($G_{\text{mand}}$)
* **Cadeia obrigatória mais longa (11 saltos):**
  `jupyter → notebook → jupyterlab → jupyter-lsp → jupyter-server → nbconvert → nbclient → nbformat → jsonschema → jsonschema-specifications → referencing → attrs`
* **Apenas 3 ciclos reais em $G_{\text{mand}}$ (0,81% dos nós)** — todos pertencentes a ecossistemas multi-pacote fortemente acoplados:
  1. Família `apache-airflow` (8 pacotes: `apache-airflow`, `apache-airflow-core`, `apache-airflow-task-sdk` e 5 `apache-airflow-providers-*`);
  2. Família `pymupdf` (3 pacotes: `pymupdf`, `pymupdf-layout`, `pymupdf4llm`);
  3. Par `oletools` $\leftrightarrow$ `pcodedmp` (2 pacotes).
* **Contraste com extras (`G_full`):** A inclusão de dependências opcionais (`[dev]`, `[test]`, `[all]`) faz os ciclos saltarem de **13 nós (0,81%) para 415 nós (26,0%)**, demonstrando que a arquitetura quase-DAG do PyPI é quebrada principalmente por extras opcionais.

### 2.3. Distribuições de Grau e Cauda Pesada (`TOPO-02`)
* **Grau de Entrada ($k_{\text{in}}$):** $\hat{\gamma}_{\text{in}} = 1{,}98 \pm 0{,}05$ ($x_{\min} = 2$, $n_{\text{tail}} = 429$, $KS = 0{,}0157$), Gini = **0,8025**. O teste de Vuong rejeita decisivamente a hipótese exponencial ($LLR = +171{,}81$, $p = 10^{-6}$), sendo estatisticamente indistinguível de log-normal ($LLR = -1{,}55$, $p = 0{,}206$). Um expoente $\gamma \approx 2$ caracteriza o regime *ultra-heavy-tailed* com variância divergente e extrema concentração em hubs (ex.: `typing-extensions`: 258, `packaging`: 111, `requests`: 102).
* **Grau de Saída ($k_{\text{out}}$):** $\hat{\gamma}_{\text{out}} = 3{,}43 \pm 0{,}31$ ($x_{\min} = 11$, $n_{\text{tail}} = 65$, $KS = 0{,}0390$), decaimento muito mais abrupto (maiores meta-pacotes: `apache-airflow-core`: 65, `prefect`: 57, `acryl-datahub`: 34).

### 2.4. Comparação com Modelos Nulos (`TOPO-03` — 20 realizações cada)

| Métrica | Empírico ($G_{\text{mand}}$) | Erdős–Rényi ($\mu \pm \sigma$) | $z_{\text{ER}}$ | Config. Model ($\mu \pm \sigma$) | $z_{\text{CM}}$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Clusterização média | **0,1673** | 0,0029 ± 0,0007 | **+239,1** | 0,0317 ± 0,0026 | **+51,6** |
| Transitividade | **0,0473** | 0,0030 ± 0,0006 | **+74,5** | 0,0156 ± 0,0013 | **+23,7** |
| Caminho médio LWCC | **3,8545** | 4,7879 ± 0,0116 | **-80,5** | 3,6186 ± 0,0157 | **+15,0** |
| LWCC (%) | **86,09%** | 99,35 ± 0,22% | -61,2 | 87,23 ± 0,30% | -3,8 |
| Assortatividade (não-dir.) | **-0,1366** | -0,0001 ± 0,0139 | **-9,8** | -0,1367 ± 0,0037 | **+0,02** |
| Assortatividade (`out-in`) | **-0,1161** | +0,0025 ± 0,0199 | **-6,0** | -0,1005 ± 0,0076 | **-2,07** |
| Nós em ciclos (%) | **0,81%** | 78,85 ± 1,13% | **-68,9** | 3,66 ± 1,51% | -1,89 |

### 2.5. Interpretação Científica de Destaque
1. **Efeito *Small-World* e Fechamento Triádico Forte:** A clusterização empírica é **57× maior** que Erdős–Rényi ($z = +239$) e **5,3× maior** que o Configuration Model ($z = +51,6$), comprovando organização modular e dependências transitivas co-declaradas além da mera heterogeneidade de graus.
2. **Disassortatividade Estrutural vs. Arquitetural:** Na projeção não-direcionada, o Configuration Model reproduz exatamente a disassortatividade empírica ($r = -0{,}1366$ vs. $-0{,}1367$, $z = +0{,}02$), mostrando que ela decorre primariamente do corte estrutural da distribuição de cauda pesada (*structural disassortativity*). Já na correlação direcionada `out-in`, há uma leve disassortatividade adicional ($z = -2{,}07$) refletindo frameworks grandes consumindo utilitários base.
3. **Supressão Arquitetural de Ciclos:** Redes aleatórias de mesma densidade têm **78,9%** dos nós presos em ciclos, contra apenas **0,81%** em $G_{\text{mand}}$ ($z = -68,9$), confirmando forte hierarquia em camadas.
