# Requirements: Projeto Final — Ciência das Redes (PyPI)

**Defined:** 2026-11-27
**Core Value:** Análise empiricamente fundamentada, metodologicamente correta e tecnicamente sofisticada da resiliência, vulnerabilidade e dinâmica temporal de queda na rede de dependências do PyPI.

---

## v1 Requirements (Obrigatórios para Entregas de 01/12 e 08/12)

### Coleta, Limpeza e Enriquecimento (`DATA`)

- [x] **DATA-01**: Selecionar os top 1.500–2.000 pacotes mais baixados do PyPI (dump oficial BigQuery via `hugovk/top-pypi-packages`) e executar fechamento transitivo completo de suas dependências obrigatórias via API oficial do PyPI (`pypi.org/pypi/{pkg}/json`), atingindo $> 1.000$ nós (piso do edital: $> 100$ nós). *(Concluído: 1.596 nós, 0 falhas 404)*
- [x] **DATA-02**: Aplicar normalização canônica **PEP 503** (`[-_.]+` → `-` em minúsculas) em todos os nós e arestas, garantindo zero duplicidades de pacotes equivalentes e removendo auto-laços. *(Concluído e verificado)*
- [x] **DATA-03**: Parsear todas as entradas de `requires_dist` segundo a especificação **PEP 508** (`packaging.requirements.Requirement`), registrando explicitamente especificador de versão, marcador de ambiente (`has_env_marker`), obrigatoriedade (`is_mandatory`) e regime de acoplamento temporal (`unpinned`, `capped`, `pinned`, `extra`). *(Concluído: 2.497 unpinned, 1.268 capped, 180 pinned, 4.932 extra)*
- [x] **DATA-04**: Enriquecer todos os nós com atributos reais de múltiplas fontes: downloads mensais (BigQuery), licença padronizada (`permissive`/`copyleft`/`other_unknown`), domínio temático oficial (`Topic :: ...`), datas de 1ª e última release, contagem de releases e **cadência empírica de releases** (`median_release_interval_days`, `mean_release_interval_days`). *(Concluído: 99,62% cadência empírica, 96,3% licenças, 79,3% domínios)*
- [x] **DATA-05**: Enriquecer todos os nós com dados reais de segurança da API **OSV.dev** (`cve_count`, `cve_high_critical_count`, `has_cve`) e exportar tabela detalhada `osv_vulns.csv` com datas reais de publicação, versão introduzida e versão corrigida para análise histórica de janela de exposição. *(Concluído: 276 nós, 2.591 CVEs deduplicadas de 4.848 registros brutos)*

### Caracterização Topológica e Modelos Nulos (`TOPO`)

- [x] **TOPO-01**: Calcular e tabular todas as propriedades estruturais da rede obrigatória $G_{\text{mand}}$ e da rede completa $G_{\text{full}}$: $|\mathcal{V}|$, $|\mathcal{E}|$, densidade, grau médio, componentes fracamente conexos (LWCC) e fortemente conexos (LSCC), verificação de aciclicidade (DAG vs. ciclos), profundidade máxima da cadeia de dependências, caminho médio e clusterização/transitividade. *(Concluído: `metricas_topologicas.csv` e `ciclos_e_cadeia_longa.json`)*
- [x] **TOPO-02**: Analisar as distribuições de grau de entrada $P(k_{in})$ e saída $P(k_{out})$ em escala log-log (CCDF), realizando ajuste de cauda pesada / lei de potência via máxima verossimilhança (Clauset-Shalizi-Newman) e comparando com distribuições alternativas (log-normal/exponencial). *(Concluído: $\hat{\gamma}_{\text{in}} = 1{,}98 \pm 0{,}05$, $p_{\text{exp}}=10^{-6}$; `fig01_distribuicao_graus_ccdf`)*
- [x] **TOPO-03**: Comparar a rede empírica contra **modelos nulos** equivalentes (Erdős–Rényi direcionado e *Directed Configuration Model* preservando a sequência de graus) em clusterização, transitividade, assortatividade de grau e distâncias, validando estatisticamente o que é estrutura não-trivial. *(Concluído: 20 ER + 20 Maslov–Sneppen em `comparacao_modelos_nulos.csv`)*

### Eixo 1 — Gargalos Estruturais e Centralidades (`CENT`)

- [x] **CENT-01**: Computar e comparar cinco medidas de importância direcionada em $G_{\text{mand}}$: *In-Degree* ($k_{in}$), **Alcance Transitivo (*Upstream Dependents*)**, *PageRank Direcionado*, *HITS* (*Authorities* e *Hubs*) e *Betweenness Centrality* direcionada. *(Concluído: `nos_centralidades.csv`, `top15_centralidades.csv`, `fig02_top_centralidades`)*
- [x] **CENT-02**: Executar decomposição em **$k$-cores** e análise de estrutura **Núcleo-Periferia (*Core-Periphery*)**, identificando o núcleo estrutural do ecossistema Python. *(Concluído: $k_{\max}=7$, 93 nós no núcleo concentrando 46,2% de prevalência de CVEs; `kcore_resumo.csv`)*
- [x] **CENT-03**: Cruzar métricas estruturais com atributos de enriquecimento (correlações de Spearman entre centralidade, downloads, idade/manutenção e CVEs) e definir um **Índice de Criticidade / Risco Sistêmico ("Efeito xkcd 2347")** destacando pacotes estruturalmente críticos com fragilidades ou exposição a CVEs. *(Concluído: `correlacoes_spearman.csv`, `dependencias_ocultas_xkcd2347.csv`, `fig03_mapa_risco_xkcd2347`)*

### Eixo 2A — Resiliência, Percolação e Falhas em Cascata (`RES`)

- [x] **RES-01**: Simular percolação / remoção sequencial de nós comparando 5 estratégias: (1) Falhas Aleatórias (média e IC de 30 execuções Monte Carlo), (2) Maior *In-Degree*, (3) Maior *PageRank*, (4) Maior *Betweenness* e (5) Maior contagem de CVEs, medindo a degradação do LWCC, ponto crítico $f_c$ e índice de robustez $R$ de Schneider. *(Concluído: $R_{\text{aleat}}=0{,}349$ vs. $R_{\text{in-deg}}=0{,}086$; `fig04_percolacao_ataques`)*
- [x] **RES-02**: Simular falhas em cascata transitivas (*Cascade Blast Radius*) no grafo reverso $G^T$, quantificando tanto o impacto de nó único (top 15 pacotes mais destrutivos) quanto a cascata acumulada para remoção dos top 1%, 2%, 5% e 10% nós (direcionado vs. aleatório). *(Concluído: 1% Greedy derruba 54,1%; `fig05_cascata_blast_radius`)*
- [x] **RES-03**: Quantificar a **exposição real a vulnerabilidades**: fração da rede direta ou transitivamente dependente de pacotes com CVEs registradas no OSV.dev (total e de severidade alta/crítica). *(Concluído: 51,8% em $G_{\text{mand}}$, 47,2% High/Critical, 68,4% em $G_{\text{full}}$; `exposicao_real_cves.csv`)*

### Eixo 2B — Dinâmica Temporal de Queda (Feedback do Professor em 03/11) (`TEMP`)

- [x] **TEMP-01**: Mapear a distribuição dos regimes de acoplamento das arestas (`unpinned`, `capped`, `pinned`, `extra`) em toda a rede e extrair o **Subgrafo de Queda Instantânea ($T = 0$)**, identificando explicitamente quais dependências derrubam outras **na hora** vs. quais atuam como **barreiras/fusíveis temporais**. *(Concluído: `fig06_instantaneo_vs_retardado`; Web 80% unpinned vs. Cloud 44%; `pydantic-core` 95% blindado por pin)*
- [x] **TEMP-02**: Implementar o **Modelo Determinístico de Tempo de Chegada (Dijkstra Temporal em $G^T$)** ponderado pela cadência empírica real de releases $\Delta t_{\text{rel}}(u)$, comparando os cenários de quebra *minor/patch* vs. quebra *major* e medindo a fração de dependentes atingidos em $t = 0, 7, 30, 90, 180, 365$ dias ($T_{50}$ e $T_{90}$) para os principais pacotes-chave. *(Concluído: `tempo_chegada_hubs.csv` e `tempo_por_salto_hops.csv`; amortecimento 71%→41%→23%→16% por salto)*
- [x] **TEMP-03**: Implementar a **Simulação Estocástica de Difusão Contínua (Modelo SI Heterogêneo — Monte Carlo)** com taxas empíricas $\lambda_u = 1 / \Delta t_{\text{rel}}(u)$ nas arestas retidas (*pinned/capped*), gerando curvas temporais com faixas de confiança e comparando perfis de propagação entre hubs-chave (ex.: `urllib3`, `typing-extensions`, `pydantic`, `numpy`, `requests`). *(Concluído: 100 MC/hub com IC 90%; `fig07_curvas_temporais_queda`)*
- [x] **TEMP-04**: Realizar a **Validação Histórica Real via OSV.dev + PyPI**: calcular a janela empírica (em dias) entre introdução, divulgação e correção de CVEs reais em pacotes centrais e demonstrar quantitativamente o **trade-off do *pinning*** (proteção contra queda imediata vs. atraso na absorção de correções de segurança). *(Concluído: mediana 491d `introduced!=0`, caso `pyasn1` com 9 CVEs High/Critical e 102,2d de lag; `fig08_validacao_osv_paradoxo_pinning`)*

### Eixo 3 — Comunidades, Alinhamento Funcional e Homofilia (`COMM`)

- [x] **COMM-01**: Aplicar detecção de comunidades (Louvain e comparação com Greedy Modularity / Label Propagation), calcular Modularidade ($Q$) frente ao modelo nulo e identificar os principais pacotes-ponte inter-comunidades (*participation coefficient* / *betweenness* entre módulos). *(Concluído: Louvain $Q=0{,}5742$ vs. nulo $0{,}3885$, $z=+105{,}6$; cartografia Guimerà–Amaral em `nos_comunidades_cartografia.csv`)*
- [x] **COMM-02**: Validar semanticamente as comunidades detectadas contra os domínios oficiais do PyPI (*Topic Classifiers*) via **NMI** (*Normalized Mutual Information*) e composição percentual de cada módulo. *(Concluído: NMI $=0{,}1667$, $z=+54{,}5, p=0{,}005$; `comunidades_resumo.csv`, `fig09_composicao_comunidades`)*
- [x] **COMM-03**: Medir **assortatividade e homofilia** (grau, licenças *permissive vs. copyleft* e presença de CVEs) e gerar visualização de alta qualidade do núcleo da rede com layout **ForceAtlas2** (`fa2_modified`), colorida por comunidade e por criticidade/risco. *(Concluído: licença $r=+0{,}111$ $p=0{,}005$, CVEs $r=+0{,}020$ n.s.; `fig10` e `fig11` ForceAtlas2)*

### Entregáveis Finais — Apresentação (01/12) e Relatório LaTeX (08/12) (`DOC`)

- [x] **DOC-01**: Gerar todas as figuras em alta resolução (PNG 300 DPI + PDF vetorial para LaTeX) com paleta consistente, legendas em português e alta legibilidade, além de tabelas consolidadas em CSV/LaTeX em `projetoFinal/tabelas/`. *(Concluído: 11 figuras `fig01`–`fig11` inspecionadas visualmente + 24 tabelas/JSONs)*
- [x] **DOC-02**: Produzir a estrutura completa da apresentação final em Markdown (`projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md`) seguindo a organização do edital (Objetivo, Rede, Abordagens, Resultados, Conclusão), com mapeamento exato de figuras/números por slide e roteiro cronometrado para **$\le 8$ minutos** (entrega: **01/12**). *(Concluído: 10 slides, 7 min 30 s + Q&A)*
- [x] **DOC-03**: Produzir o relatório escrito final em **LaTeX pronto para Overleaf** (`projetoFinal/relatorio_latex/main.tex` + `referencias.bib` + figuras), cobrindo todos os itens obrigatórios do edital, com equações formais, resultados seletivos e interpretação aprofundada (entrega: **08/12**). *(Concluído e auditado + ZIP `relatorio_latex_overleaf.zip`)*

---

## Matriz de Rastreabilidade (Requisitos → Fases)

| Fase | Requisitos Cobertos | Prazo-Alvo |
| :--- | :--- | :---: |
| **Fase 1:** Coleta, Limpeza e Enriquecimento | `DATA-01`, `DATA-02`, `DATA-03`, `DATA-04`, `DATA-05` | 27/11 |
| **Fase 2:** Caracterização Topológica e Modelos Nulos | `TOPO-01`, `TOPO-02`, `TOPO-03` | 28/11 |
| **Fase 3:** Eixo 1 — Gargalos Estruturais e Centralidades | `CENT-01`, `CENT-02`, `CENT-03` | 28/11 |
| **Fase 4:** Eixo 2 — Resiliência, Cascatas e Tempo de Queda | `RES-01`, `RES-02`, `RES-03`, `TEMP-01`, `TEMP-02`, `TEMP-03`, `TEMP-04` | 29/11 |
| **Fase 5:** Eixo 3 — Comunidades, Homofilia e Visualização | `COMM-01`, `COMM-02`, `COMM-03` | 29/11 |
| **Fase 6:** Estrutura de Slides (01/12) e Relatório `.tex` (08/12) | `DOC-01`, `DOC-02`, `DOC-03` | 30/11 (slides) / 01–07/12 (LaTeX) |
