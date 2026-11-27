# Roadmap: Resiliência, Vulnerabilidade e Tempo de Queda no Ecossistema PyPI

## Visão Geral

Este roadmap conduz o desenvolvimento do projeto final de Ciência das Redes em **6 fases sequenciais e verificáveis**, da construção rigorosa do grafo enriquecido (Fase 1) até a entrega da estrutura de slides em Markdown para **01/12** e do relatório acadêmico completo em LaTeX para Overleaf em **08/12** (Fase 6). A Fase 4 incorpora integralmente o pedido adicional do Prof. Ricardo Lüders sobre **dinâmica temporal de queda**.

---

## Fases

- [x] **Phase 1: Coleta, Limpeza, Normalização e Enriquecimento** — Coletar top 1.500–2.000 pacotes do PyPI + fechamento transitivo, normalizar via PEP 503, parsear regimes temporais PEP 508 e enriquecer com histórico de releases e OSV.dev. *(Concluída em 27/11: 1.596 nós, 3.945 arestas obrigatórias, 4.932 extras, 2.591 CVEs únicas)*
- [x] **Phase 2: Caracterização Topológica e Modelos Nulos** — Extrair todas as propriedades estruturais da rede, ajustar distribuições de grau (CCDF / lei de potência) e validar contra Erdős–Rényi e Configuration Model direcionado. *(Concluída em 27/11: $\hat{\gamma}_{\text{in}}=1{,}98$, clustering $57\times$ ER / $5{,}3\times$ CM, cadeia máx. 11 saltos)*
- [x] **Phase 3: Eixo 1 — Gargalos Estruturais, Centralidades e Efeito xkcd 2347** — Calcular centralidades direcionadas (In-Degree, Alcance Transitivo, PageRank, HITS, Betweenness), decomposição em $k$-cores e índice de risco sistêmico. *(Concluída em 27/11: `typing-extensions` 37,7%, `pycparser` 195× amplificação, núcleo $k=7$ com 46,2% CVEs)*
- [x] **Phase 4: Eixo 2 — Resiliência, Cascatas e Dinâmica Temporal de Queda** — Simular percolação sob 5 ataques vs. falhas aleatórias, calcular *Blast Radius* e exposição real a CVEs, e modelar o tempo de queda (instantâneo vs. retardado, Dijkstra temporal, SI estocástico e validação histórica OSV.dev). *(Concluída em 27/11: $R_{\text{in-deg}}=0{,}086$ vs. $0{,}349$, 1% derruba 54,1%, 51,8% expostos a CVEs, amortecimento 71%→16% em saltos, Paradoxo do Pinning `pyasn1=102d`)*
- [x] **Phase 5: Eixo 3 — Comunidades, Alinhamento Funcional e Homofilia** — Detectar comunidades (Louvain/Greedy), validar via NMI contra tópicos do PyPI, medir homofilia de grau/licenças/CVEs e renderizar mapa ForceAtlas2. *(Concluída em 27/11: $Q=0{,}574$, NMI $z=+54{,}5$, homofilia de licença $p=0{,}005$, CVEs não-homofílicas, mapas ForceAtlas2 `fig10`–`fig11`)*
- [x] **Phase 6: Consolidação dos Entregáveis Finais (Slides 01/12 e Relatório LaTeX 08/12)** — Produzir estrutura final da apresentação em Markdown (máx. 8 min) e projeto completo `.tex` pronto para compilação no Overleaf. *(Concluída em 27/11: `ESTRUTURA_SLIDES_FINAL.md`, `main.tex`, `referencias.bib` e `relatorio_latex_overleaf.zip` auditados 100%)*

---

## Detalhamento das Fases

### Phase 1: Coleta, Limpeza, Normalização e Enriquecimento
**Goal:** Construir e congelar localmente o dataset definitivo da rede direcionada do PyPI com metadados temporais, estruturais e de segurança (CVEs).
**Depends on:** Nenhuma (primeira fase)
**Requirements:** `DATA-01`, `DATA-02`, `DATA-03`, `DATA-04`, `DATA-05`
**Success Criteria** (o que deve ser VERDADEIRO ao concluir):
  1. `projetoFinal/dados/rede_pypi.graphml`, `nos.csv`, `arestas.csv` e `osv_vulns.csv` existem, são legíveis e possuem $> 1.000$ nós (estimado 1.800–3.500 nós).
  2. Zero duplicidades de nomes equivalentes segundo PEP 503 (ex.: nenhum par `foo_bar` e `foo-bar`) e zero auto-laços.
  3. 100% das arestas possuem `coupling_regime` válido em `{unpinned, capped, pinned, extra}` e flag `is_mandatory`.
  4. Nós coletados possuem `median_release_interval_days`, `license_group`, `domain`, `downloads_30d` e contagens reais do OSV.dev (`cve_count`, `cve_high_critical_count`).
**Plans:** 1 plano (`01-PLAN.md`)
- [x] `01-01`: Implementar e executar `projetoFinal/src/01_coleta_enriquecimento.py`, salvar snapshots locais e validar integridade em `01-VERIFICATION.md`.

---

### Phase 2: Caracterização Topológica e Modelos Nulos
**Goal:** Descrever formalmente as propriedades globais da rede do PyPI e provar estatisticamente sua estrutura não-aleatória frente a modelos nulos.
**Depends on:** Phase 1
**Requirements:** `TOPO-01`, `TOPO-02`, `TOPO-03`
**Success Criteria:**
  1. Tabela comparativa completa ($G_{\text{mand}}$ vs. $G_{\text{full}}$ vs. Erdős–Rényi vs. Configuration Model direcionado) salva em `projetoFinal/tabelas/metricas_topologicas.csv`.
  2. Verificação explícita de DAG vs. ciclos (listando ciclos encontrados, se existirem) e profundidade máxima da cadeia de dependências.
  3. Gráficos CCDF log-log de $k_{in}$ e $k_{out}$ com estimativa do expoente $\gamma$ e teste de ajuste salvos em `projetoFinal/figuras/`.
**Plans:** 1 plano (`02-PLAN.md`)
- [x] `02-01`: Implementar e executar `projetoFinal/src/02_analise_topologica.py`, gerar tabelas e figuras de distribuição/modelos nulos.

---

### Phase 3: Eixo 1 — Gargalos Estruturais, Centralidades e Efeito xkcd 2347
**Goal:** Identificar os pacotes-chave invisíveis da infraestrutura Python, sua estrutura núcleo-periferia e os maiores pontos de risco sistêmico.
**Depends on:** Phase 2
**Requirements:** `CENT-01`, `CENT-02`, `CENT-03`
**Success Criteria:**
  1. Tabela de centralidades (`nos_centralidades.csv`) calculada para todos os nós de $G_{\text{mand}}$ com In-Degree, Upstream Dependents, PageRank, HITS (Authority/Hub), Betweenness e $k$-core.
  2. Matriz de correlações de Spearman (centralidades $\times$ downloads $\times$ idade/cadência $\times$ CVEs) com p-valores registrada.
  3. Ranking e visualização do Índice de Risco Sistêmico ("Efeito xkcd 2347") gerados em `projetoFinal/figuras/` e `projetoFinal/tabelas/`.
**Plans:** 1 plano (`03-PLAN.md`)
- [x] `03-01`: Implementar e executar `projetoFinal/src/03_centralidades_gargalos.py`, consolidando rankings, $k$-cores e mapa de risco.

---

### Phase 4: Eixo 2 — Resiliência, Cascatas e Dinâmica Temporal de Queda
**Goal:** Avaliar a robustez da rede sob ataques adversariais e responder integralmente à pergunta do professor sobre **tempo de queda** (impacto instantâneo vs. retardado e estimativa em dias).
**Depends on:** Phase 3
**Requirements:** `RES-01`, `RES-02`, `RES-03`, `TEMP-01`, `TEMP-02`, `TEMP-03`, `TEMP-04`
**Success Criteria:**
  1. Curvas de percolação (LWCC e índice $R$ de Schneider) para 5 estratégias de ataque + baseline Monte Carlo de 30 execuções aleatórias geradas e tabuladas.
  2. *Blast Radius* de nó único (top 15) e cascata acumulada + taxa real de exposição transitiva a CVEs existentes no OSV.dev calculados.
  3. Quantificação completa do **subgrafo de queda instantânea ($T = 0$)** vs. dependentes retidos por *pinning/capping*, com curvas temporais $F(t)$ (Dijkstra determinístico + SI estocástico Monte Carlo em $t \in [0, 365]$ dias, marcos $T_{50}$ e $T_{90}$) nos cenários *minor/patch* e *major*.
  4. Análise histórica real de janelas de exposição de CVEs (OSV.dev + PyPI) demonstrando o trade-off do *pinning*.
**Plans:** 2 planos (`04-PLAN.md`)
- [x] `04-01`: Implementar `projetoFinal/src/04a_percolacao_cascatas.py` (percolação, *Blast Radius*, exposição real a CVEs).
- [x] `04-02`: Implementar `projetoFinal/src/04b_dinamica_temporal_queda.py` (acoplamento PEP 508, subgrafo $T=0$, Dijkstra temporal, SI estocástico e validação histórica OSV.dev).

---

### Phase 5: Eixo 3 — Comunidades, Alinhamento Funcional e Homofilia
**Goal:** Revelar a arquitetura modular do PyPI, validar contra domínios reais, medir homofilia de atributos e produzir visualização de impacto da rede.
**Depends on:** Phase 3
**Requirements:** `COMM-01`, `COMM-02`, `COMM-03`
**Success Criteria:**
  1. Partições Louvain e Greedy Modularity comparadas por Modularidade $Q$ (vs. modelo nulo) e NMI contra `domain` oficial do PyPI.
  2. Coeficientes de assortatividade/homofilia calculados para grau, `license_group` e `has_cve` (com significância estatística / comparação com modelo nulo).
  3. Mapa visual do núcleo do ecossistema renderizado com ForceAtlas2 (`fa2_modified`) em alta resolução (PNG 300 DPI + PDF vetorial).
**Plans:** 1 plano (`05-PLAN.md`)
- [x] `05-01`: Implementar e executar `projetoFinal/src/05_comunidades_homofilia.py`, gerando figuras ForceAtlas2, composição de módulos e tabelas de homofilia.

---

### Phase 6: Consolidação dos Entregáveis Finais (Slides 01/12 e Relatório LaTeX 08/12)
**Goal:** Consolidar todos os achados em dois entregáveis finais de excelência: estrutura completa dos slides em Markdown (01/12) e relatório técnico em LaTeX pronto para Overleaf (08/12).
**Depends on:** Phases 1–5
**Requirements:** `DOC-01`, `DOC-02`, `DOC-03`
**Success Criteria:**
  1. Todas as figuras finais conferidas em `projetoFinal/figuras/` (300 DPI PNG + PDF vetorial) sem sobreposição de rótulos.
  2. `projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md` pronto, estruturado nas 5 seções do edital, indicando exatamente cada figura e número-chave, com roteiro cronometrado para ~7 min 30s ($\le 8$ min).
  3. `projetoFinal/relatorio_latex/main.tex` e `referencias.bib` completos, sintaticamente válidos para Overleaf, com todos os números 100% consistentes com `projetoFinal/tabelas/` e cobrindo todas as seções exigidas em `trabalhoRL.pdf`.
**Plans:** 2 planos (`06-PLAN.md`)
- [x] `06-01`: Produzir `projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md` (prioridade para 01/12).
- [x] `06-02`: Produzir projeto completo `projetoFinal/relatorio_latex/` (`main.tex`, `referencias.bib` e cópia/vinculação das figuras para upload direto no Overleaf, entrega 08/12).
