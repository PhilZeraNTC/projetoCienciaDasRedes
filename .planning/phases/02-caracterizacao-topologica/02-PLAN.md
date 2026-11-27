# Phase 02 Plan: Caracterização Topológica e Comparação com Modelos Nulos

**Fase:** 2 de 6
**Depende de:** Fase 1 (`projetoFinal/dados/rede_pypi.graphml`, `nos.csv`, `arestas.csv`)
**Requisitos:** `TOPO-01`, `TOPO-02`, `TOPO-03`
**Script alvo:** `projetoFinal/src/02_analise_topologica.py`
**Interpretador:** `.venv/bin/python`

---

## 1. Objetivo
Caracterizar matematicamente a rede empírica $G_{\text{mand}}$ (e compará-la com $G_{\text{full}}$ incluindo extras), testar a presença de cauda pesada / lei de potência nas distribuições de grau e validar estatisticamente suas propriedades frente a modelos nulos direcionados.

## 2. Tarefas Planejadas

### Tarefa 2.1 — Métricas Estruturais Globais (`TOPO-01`)
Calcular para $G_{\text{mand}}$ e $G_{\text{full}}$:
* $|\mathcal{V}|$, $|\mathcal{E}|$, densidade, grau médio $\langle k_{in} \rangle = \langle k_{out} \rangle$, mediana e máximo de $k_{in}$ e $k_{out}$, fração de nós isolados e folhas ($k_{out} = 0$, pacotes sem dependências).
* Conectividade: número de WCCs e SCCs, tamanho e fração do LWCC e do LSCC.
* Aciclicidade: `nx.is_directed_acyclic_graph(G_mand)`. Caso existam ciclos (dependências circulares), extrair os SCCs com tamanho $> 1$ e listar os pacotes envolvidos; sobre a condensação (DAG de SCCs), calcular a **profundidade máxima da cadeia de dependências** (`nx.dag_longest_path`) e listar o caminho mais longo real!
* Distâncias e agrupamento: comprimento médio de caminho e diâmetro no LWCC não-direcionado (e distâncias médias direcionadas entre pares alcançáveis), coeficiente de clusterização médio e transitividade no grafo não-direcionado subjacente, reciprocidade.

### Tarefa 2.2 — Distribuições de Grau e Lei de Potência (`TOPO-02`)
* Plotar $P(K \ge k)$ (CCDF — *Complementary Cumulative Distribution Function*) em escala log-log para $k_{in}$ e $k_{out}$ em $G_{\text{mand}}$.
* Implementar estimador de máxima verossimilhança discreto de **Clauset-Shalizi-Newman** (usando `numpy`/`scipy`) para estimar $x_{\min}$, o expoente $\hat{\gamma}$, estatística KS e razão de verossimilhança (*log-likelihood ratio*) contra exponencial e log-normal.
* Salvar figura `projetoFinal/figuras/fig01_distribuicao_graus_ccdf.png` (300 DPI) e `.pdf`.

### Tarefa 2.3 — Modelos Nulos (`TOPO-03`)
* Gerar **20 realizações** de:
  1. **Erdős–Rényi direcionado** $G(n, m)$ com mesmo $|\mathcal{V}|$ e $|\mathcal{E}|$;
  2. **Directed Configuration Model** (removendo multiarestas/auto-laços ou usando *directed edge-swapping* / Maslov-Sneppen preservando exatamente $(k_{in}, k_{out})$ de cada nó).
* Comparar média $\pm$ desvio padrão e *z-score* para: clusterização média, transitividade, tamanho do LWCC, caminho médio no LWCC e assortatividade de grau.
* Salvar tabela `projetoFinal/tabelas/metricas_topologicas.csv` e resumo estruturado em `projetoFinal/tabelas/comparacao_modelos_nulos.csv`.

## 3. Critérios de Verificação (`02-VERIFICATION.md`)
1. `metricas_topologicas.csv` e `comparacao_modelos_nulos.csv` gerados sem NaNs inesperados.
2. Figura `fig01_distribuicao_graus_ccdf.png` e `.pdf` inspecionadas visualmente (rótulos legíveis, sem cortes).
3. Verificação de ciclos e cadeia de dependência mais longa explicitamente documentadas no `02-SUMMARY.md`.
4. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` (`TOPO-01..03`).
