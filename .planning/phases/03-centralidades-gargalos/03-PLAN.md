# Phase 03 Plan: Eixo 1 — Gargalos Estruturais, Centralidades e Efeito xkcd 2347

**Fase:** 3 de 6
**Depende de:** Fase 2 (`projetoFinal/dados/rede_pypi.graphml`, `nos.csv`)
**Requisitos:** `CENT-01`, `CENT-02`, `CENT-03`
**Script alvo:** `projetoFinal/src/03_centralidades_gargalos.py`
**Interpretador:** `.venv/bin/python`

---

## 1. Objetivo
Mapear a hierarquia estrutural do PyPI, revelar os pacotes de infraestrutura invisíveis (*Efeito xkcd 2347*), decompor a rede em núcleo-periferia ($k$-cores) e cruzar centralidade com adoção (downloads), manutenção (cadência/idade) e risco de segurança (CVEs).

## 2. Tarefas Planejadas

### Tarefa 3.1 — Centralidades Direcionadas e Alcance Transitivo (`CENT-01`)
Sobre $G_{\text{mand}}$ ($u \to v$: $u$ depende de $v$):
* **In-Degree ($k_{in}$)** e **Out-Degree ($k_{out}$)**;
* **Alcance Transitivo (*Upstream Dependents*):** para cada nó $v$, `len(nx.ancestors(G_mand, v))` — número total de pacotes que dependem direta ou indiretamente de $v$ (fração $B(v) = |\text{ancestors}(v)| / (|\mathcal{V}| - 1)$);
* **PageRank Direcionado** (`alpha=0.85`): importância recursiva no grafo de dependências;
* **HITS** (`nx.hits`): *Authorities* (bibliotecas de base) vs. *Hubs* (frameworks/meta-pacotes que integram muitas bibliotecas);
* **Betweenness Centrality Direcionada** (`nx.betweenness_centrality`): bibliotecas-ponte que conectam cadeias distintas.

### Tarefa 3.2 — Decomposição em $k$-Cores e Núcleo-Periferia (`CENT-02`)
* Computar `nx.core_number` no grafo não-direcionado subjacente de $G_{\text{mand}}$ (removendo auto-laços).
* Mapear a distribuição de nós por casca (*k-shell*), identificar $k_{\max}$ e listar os pacotes que pertencem ao núcleo máximo ($k_{\max}$-core), analisando sua concentração de downloads, alcance transitivo e CVEs frente à periferia.

### Tarefa 3.3 — Cruzamento com Enriquecimento e Índice de Risco Sistêmico ("xkcd 2347") (`CENT-03`)
* Calcular matriz de correlações de **Spearman** (com $p$-valores via `scipy.stats.spearmanr`) entre: `in_degree`, `upstream_dependents`, `pagerank`, `betweenness`, `k_core`, `downloads_30d`, `age_days`, `days_since_last_release`, `median_release_interval_days` e `cve_count`.
* Construir um **Índice de Risco Sistêmico Composto** (transparente e normalizado por percentil/min-max), combinando:
  * **Impacto Estrutural:** alcance transitivo (`upstream_dependents`) e `pagerank`;
  * **Fragilidade / Exposição:** histórico de CVEs (`log1p(cve_count)` + severidade alta/crítica) e/ou baixa frequência de manutenção (`days_since_last_release`);
  * **Contraste "Invisibilidade" (xkcd 2347):** destacar também pacotes cujo *ranking* de alcance transitivo é muito superior ao seu *ranking* de dependência direta (dependências ocultas de 2º/3º nível).
* Salvar:
  * `projetoFinal/tabelas/nos_centralidades.csv`
  * `projetoFinal/tabelas/top15_centralidades.csv`
  * `projetoFinal/tabelas/correlacoes_spearman.csv`
  * `projetoFinal/figuras/fig02_top_centralidades.png` (e `.pdf`)
  * `projetoFinal/figuras/fig03_mapa_risco_xkcd2347.png` (e `.pdf`) — scatter plot *Downloads vs. Alcance Transitivo* com cor = CVEs e rótulos nos nós críticos.

## 3. Critérios de Verificação (`03-VERIFICATION.md`)
1. Todos os nós de $G_{\text{mand}}$ possuem todas as métricas calculadas em `nos_centralidades.csv` sem erros de convergência (PageRank e HITS convergidos).
2. Figuras `fig02` e `fig03` legíveis, sem colisão de textos.
3. Top-15 pacotes de cada métrica e principais achados registrados no `03-SUMMARY.md`.
4. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` (`CENT-01..03`).
