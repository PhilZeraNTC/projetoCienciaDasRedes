# Phase 04 Plan: Eixo 2 — Resiliência, Cascatas e Dinâmica Temporal de Queda

**Fase:** 4 de 6 (2 planos internos: `04-01` e `04-02`)
**Depende de:** Fase 3 (`projetoFinal/dados/rede_pypi.graphml`, `nos.csv`, `arestas.csv`, `osv_vulns.csv`, `tabelas/nos_centralidades.csv`)
**Requisitos:** `RES-01`, `RES-02`, `RES-03`, `TEMP-01`, `TEMP-02`, `TEMP-03`, `TEMP-04`
**Scripts alvo:** `projetoFinal/src/04a_percolacao_cascatas.py` e `projetoFinal/src/04b_dinamica_temporal_queda.py`
**Interpretador:** `.venv/bin/python`

---

## 1. Objetivo
Avaliar rigorosamente a robustez do PyPI sob ataques adversariais vs. falhas aleatórias (`04-01`) e **responder integralmente ao pedido do Prof. Ricardo Lüders sobre tempo de queda** (`04-02`): quais dependências quebram **na hora**, quais **resistem inicialmente** e **quantos dias** a queda demora para se propagar pelo ecossistema.

---

## 2. Plano `04-01`: Percolação, Blast Radius e Exposição Real a CVEs (`04a_percolacao_cascatas.py`)

### Tarefa 4.1 — Percolação / Robustez Clássica (`RES-01`)
* Simular remoção progressiva de fração $f \in [0, 0.5]$ dos nós de $G_{\text{mand}}$ sob **5 estratégias**:
  1. **Falhas Aleatórias:** 30 execuções Monte Carlo (média + faixa de desvio padrão / IC 95%);
  2. **Ataque por In-Degree ($k_{in}$);**
  3. **Ataque por PageRank Direcionado;**
  4. **Ataque por Betweenness Centrality;**
  5. **Ataque Guiado por CVEs** (maior `cve_count`, desempate por `upstream_dependents`).
* Medir a cada passo o tamanho relativo do LWCC $S(f) = |\text{LWCC}(f)| / |\mathcal{V}|$, o ponto crítico $f_c$ (onde $S(f) < 0.1$ ou pico da suscetibilidade $\chi$) e o **Índice de Robustez de Schneider**:
  $$R = \frac{1}{N} \sum_{q=1}^{N} S(q/N)$$
* Salvar `projetoFinal/tabelas/percolacao_resumo.csv` e `projetoFinal/figuras/fig04_percolacao_ataques.png` (e `.pdf`).

### Tarefa 4.2 — Simulação Realista de Cascata (*Cascade Blast Radius*) (`RES-02`)
* No grafo reverso $G^T_{\text{mand}}$, se um conjunto de nós $S$ falha, todo nó $u$ alcançável a partir de $S$ em $G^T_{\text{mand}}$ quebra em efeito dominó (*quebra transitiva*).
* Calcular:
  1. **Single-Node Blast Radius:** ranking dos top 15 pacotes individuais cuja queda derruba a maior fração do ecossistema (diferenciando impacto direto $h=1$ vs. indireto $h \ge 2$).
  2. **Cascata Acumulada (Top-$k$):** comparar fração da rede quebrada ao remover os $k$ primeiros nós (1, 5, 10, 20, 50, 100 — e 1%, 2%, 5%) sob ataques direcionados (Alcance Transitivo / PageRank / In-Degree / CVEs) vs. falhas aleatórias (30 execuções).
* Salvar `projetoFinal/tabelas/blast_radius_top20.csv` e `projetoFinal/figuras/fig05_cascata_blast_radius.png` (e `.pdf`).

### Tarefa 4.3 — Exposição Real a CVEs Existentes (`RES-03`)
* Identificar o conjunto $V_{\text{CVE}} = \{v : \text{cve\_count}(v) > 0\}$ e o subconjunto crítico $V_{\text{CVE-HC}}$ (severidade alta/crítica).
* Calcular quantos nós do ecossistema são diretamente vulneráveis, quantos dependem diretamente ($h=1$) e quantos estão **transitivamente expostos** ($h \ge 2$) via $G^T_{\text{mand}}$.

---

## 3. Plano `04-02`: Dinâmica Temporal de Queda (`04b_dinamica_temporal_queda.py`)

### Tarefa 4.4 — Anatomia do Acoplamento PEP 508 e Subgrafo de Queda Instantânea (`TEMP-01`)
* Quantificar em toda a rede a proporção de arestas `unpinned`, `capped`, `pinned` e `extra`, e analisar como essa proporção varia por domínio (`domain`) e entre o núcleo ($k$-core alto) vs. periferia.
* Extrair o **Subgrafo de Queda Instantânea ($G_{\text{inst}}$)**:
  * *Cenário Minor/Patch:* arestas `unpinned` + `capped` ($\tau = 0$);
  * *Cenário Major:* apenas arestas `unpinned` ($\tau = 0$).
* Para os top 15 pacotes-chave (por *Blast Radius*), decompor seu impacto total em:
  1. **Afetados na hora ($T = 0$)**;
  2. **Afetados com atraso ($0 < T < \infty$)** — protegidos inicialmente por *pinning* ou teto;
  3. **Impacto adicional condicional** quando arestas `extra` são incluídas ($G_{\text{full}}$).
* Salvar `projetoFinal/tabelas/impacto_instantaneo_vs_retardado.csv` e `projetoFinal/figuras/fig06_instantaneo_vs_retardado.png` (e `.pdf`).

### Tarefa 4.5 — Tempo de Chegada (Dijkstra Temporal em $G^T$) (`TEMP-02`)
* Calibrar os pesos temporais $\tau_{vu}$ em $G^T_{\text{mand}}$ com a cadência empírica real `median_release_interval_days` de $u$:
  * $\tau_{vu} = 0$ para arestas abertas no cenário considerado;
  * $\tau_{vu} = \frac{1}{2}\Delta t_{\text{rel}}(u)$ (tempo médio esperado de espera sob processo de renovação) e análise de sensibilidade com $\Delta t_{\text{rel}}(u)$ completo para arestas com barreira (*pinned* / *capped* em quebra *major*).
* Calcular $T(u \mid v_0)$ via Dijkstra para os principais hubs (ex.: top 5–8 hubs de diferentes domínios, como `typing-extensions`, `urllib3`, `packaging`, `pydantic`, `numpy`, `requests`, `botocore`).
* Reportar a curva $F(t)$ em $t \in \{0, 7, 30, 90, 180, 365\}$ dias, além de $T_{50}$ (mediana do tempo até atingir 50% dos dependentes) e $T_{90}$, e analisar o tempo médio de chegada por distância em saltos ($h = 1, 2, 3, \dots$).

### Tarefa 4.6 — Simulação Estocástica de Difusão (Modelo SI Heterogêneo — Monte Carlo) (`TEMP-03`)
* Rodar 100 simulações estocásticas por hub-chave onde cada aresta com barreira propaga com tempo exponencial $\text{Exp}(\lambda_u = 1/\Delta t_{\text{rel}}(u))$ e arestas abertas propagam em $t = 0$.
* Gerar curvas de propagação temporal $F(t)$ com banda de confiança (percentis 5%–95%) comparando o cenário *Minor/Patch* vs. *Major* e comparando hubs de velocidade rápida vs. lenta.
* Salvar `projetoFinal/tabelas/tempo_chegada_hubs.csv` e `projetoFinal/figuras/fig07_curvas_temporais_queda.png` (e `.pdf`).

### Tarefa 4.7 — Validação Empírica Histórica (OSV.dev + PyPI) (`TEMP-04`)
* Usar `projetoFinal/dados/osv_vulns.csv` para calcular a distribuição empírica de `exposure_days` (tempo real entre versão vulnerável introduzida e versão corrigida) e `disclosure_to_fix_days` nos pacotes da rede.
* Demonstrar quantitativamente o **Paradoxo do Pinning**: comparar a redução da fração de queda instantânea ($t = 0$) proporcionada por arestas *pinned/capped* versus o atraso adicional (em dias) imposto à absorção de correções de CVEs reais!
* Salvar `projetoFinal/tabelas/validacao_historica_osv.csv` e `projetoFinal/figuras/fig08_validacao_osv_paradoxo_pinning.png` (e `.pdf`).

## 4. Critérios de Verificação (`04-VERIFICATION.md`)
1. Consistência matemática: para qualquer nó $v_0$, `instantaneos + retardados == alcance_transitivo_total` em $G_{\text{mand}}$.
2. Curvas $F(t)$ são monotonicamente não-decrescentes e convergem ao *Blast Radius* total para $t \to \infty$.
3. Índice $R$ de ataques direcionados estritamente menor que $R$ de falhas aleatórias (validando a vulnerabilidade de redes de cauda pesada).
4. Figuras `fig04` a `fig08` salvas em PNG 300 DPI + PDF vetorial e verificadas.
5. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` (`RES-01..03`, `TEMP-01..04`).
