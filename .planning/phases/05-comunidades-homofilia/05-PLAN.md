# Phase 05 Plan: Eixo 3 — Comunidades, Alinhamento Funcional e Homofilia

**Fase:** 5 de 6
**Depende de:** Fase 3 (`projetoFinal/dados/rede_pypi.graphml`, `tabelas/nos_centralidades.csv`)
**Requisitos:** `COMM-01`, `COMM-02`, `COMM-03`
**Script alvo:** `projetoFinal/src/05_comunidades_homofilia.py`
**Interpretador:** `.venv/bin/python`

---

## 1. Objetivo
Detectar a estrutura modular do ecossistema PyPI, validar semanticamente os clusters contra os domínios oficiais de software, quantificar homofilia de grau, licenças e vulnerabilidades, e produzir a visualização topológica principal da rede via ForceAtlas2.

## 2. Tarefas Planejadas

### Tarefa 5.1 — Detecção de Comunidades e Pontes Inter-Módulos (`COMM-01`)
* Sobre o LWCC não-direcionado de $G_{\text{mand}}$:
  * Executar **Louvain** (`nx.community.louvain_communities`, semente fixa `seed=42`, testando `resolution` em `{0.8, 1.0, 1.2}`) e **Greedy Modularity** (`nx.community.greedy_modularity_communities`).
  * Calcular Modularidade $Q$ para ambos e comparar contra a modularidade média do modelo nulo (Configuration Model).
  * Calcular o **Coeficiente de Participação ($P_i$)** de Guimerà-Amaral para identificar nós **conectores/pontes** (alto $P_i$ e alta centralidade — pacotes usados transversalmente por todas as comunidades, como `packaging`, `typing-extensions`, `certifi`).

### Tarefa 5.2 — Alinhamento Funcional (Comunidades vs. Domínios PyPI) (`COMM-02`)
* Implementar **NMI** (*Normalized Mutual Information*) e **ARI** (*Adjusted Rand Index*) em `numpy`/`scipy` sobre os nós com domínio classificado (`domain != "other_unknown"`), comparando a partição Louvain contra `domain`.
* Construir tabela de composição das top 8–10 maiores comunidades: tamanho, domínio predominante, top 5 pacotes representativos, taxa de CVEs da comunidade e proporção de arestas *unpinned* vs. *pinned*.
* Salvar `projetoFinal/tabelas/comunidades_resumo.csv` e `projetoFinal/figuras/fig09_composicao_comunidades.png` (e `.pdf`).

### Tarefa 5.3 — Homofilia e Assortatividade (`COMM-03`)
* Calcular:
  * **Assortatividade de grau** direcionada (`in-in`, `in-out`, `out-in`, `out-out` via `nx.degree_pearson_correlation_coefficient`);
  * **Assortatividade / Homofilia de licenças** (`nx.attribute_assortativity_coefficient` em `license_group`, mais matriz de mistura $e_{ij}$ verificando conexões entre `permissive` e `copyleft`);
  * **Homofilia de vulnerabilidades** (`has_cve`) e **homofilia de domínio** (`domain`), comparando cada coeficiente contra 200 permutações aleatórias dos rótulos (*permutation test* para p-valor empírico!).
* Salvar `projetoFinal/tabelas/homofilia_assortatividade.csv`.

### Tarefa 5.4 — Visualização Topológica com ForceAtlas2 (`COMM-03`)
* Selecionar o núcleo legível da rede (ex.: $k$-core $\ge 2$ ou top 350–500 nós por conectividade/alcance dentro do LWCC, evitando "hairball" ilegível) e calcular coordenadas com `fa2_modified.ForceAtlas2`.
* Renderizar duas visualizações de altíssimo impacto visual:
  * `projetoFinal/figuras/fig10_rede_forceatlas2_comunidades.png` (e `.pdf`): tamanho do nó $\propto \log(\text{upstream\_dependents} + 1)$, cor = comunidade Louvain, rótulos limpos nos principais hubs de cada comunidade;
  * `projetoFinal/figuras/fig11_rede_forceatlas2_risco.png` (e `.pdf`): mesmo layout, colorido por risco/exposição a CVEs e queda instantânea.

## 3. Critérios de Verificação (`05-VERIFICATION.md`)
1. Modularidade $Q$, NMI e p-valores de homofilia documentados em tabelas CSV.
2. Visualizações ForceAtlas2 conferidas visualmente (clareza, contraste, legenda completa, sem sobreposição grave de rótulos).
3. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` (`COMM-01..03`).
