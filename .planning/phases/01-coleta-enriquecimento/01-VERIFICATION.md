# Phase 01 Verification: Coleta, Limpeza, Normalização e Enriquecimento

**Data da verificação:** 2026-11-27
**Resultado geral:** **APROVADA (5/5 critérios atendidos)**

| # | Critério de Sucesso (`ROADMAP.md` / `01-PLAN.md`) | Resultado Observado | Status |
| :---: | :--- | :--- | :---: |
| 1 | Arquivos `rede_pypi.graphml`, `nos.csv`, `arestas.csv`, `osv_vulns.csv` legíveis e com $|\mathcal{V}| \ge 1.500$ | Reload GraphML confirmado: **1.596 nós**, **8.877 arestas** (3.945 obrigatórias + 4.932 extras); 100% consistente com CSVs. | PASS |
| 2 | Fechamento transitivo completo de $G_{\text{mand}}$ | 5 ondas BFS encerradas com 0 novas dependências; **0 pacotes 404** e **0 arestas obrigatórias descartadas**. | PASS |
| 3 | Zero duplicidades PEP 503 e zero auto-laços | `len(set(canon(n))) == 1596 == len(G.nodes)`; `(source == target).sum() == 0`; `typing-extensions` consolidado (258 in-degree, sem `typing_extensions`). | PASS |
| 4 | 100% das arestas com `coupling_regime` válido e amostra PEP 508 coerente | Regimes exatamente em `{unpinned, capped, pinned, extra}` (2.497 / 1.268 / 180 / 4.932); inspeção manual de amostras confirmou precisão do parser `packaging.requirements`. | PASS |
| 5 | Cobertura de cadência de releases, licenças, domínios e OSV auditada | Cadência empírica: **99,62%**; Licenças: **96,3%**; Domínios: **79,3%**; OSV: **276 nós**, **2.591 vulnerabilidades deduplicadas** (98,9% com severidade, 2.425 com `exposure_days`). | PASS |

## Notas de Auditoria
* Nenhum valor `NaN` crítico nas colunas estruturais de `nos.csv` ou `arestas.csv`.
* `nx.read_graphml('projetoFinal/dados/rede_pypi.graphml')` validado com preservação dos tipos booleanos/numéricos/string.
* Base congelada em `projetoFinal/dados/` — Fases 2 a 6 operam **100% offline e determinísticas** sobre este snapshot.
