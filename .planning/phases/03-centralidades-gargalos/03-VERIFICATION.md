# Phase 03 Verification: Eixo 1 — Gargalos Estruturais, Centralidades e Efeito xkcd 2347

**Data da verificação:** 2026-11-27
**Resultado geral:** **APROVADA (4/4 critérios atendidos)**

| # | Critério de Sucesso (`ROADMAP.md` / `03-PLAN.md`) | Resultado Observado | Status |
| :---: | :--- | :--- | :---: |
| 1 | `nos_centralidades.csv` calculado para todos os 1.596 nós sem NaNs/erros de convergência | PageRank e HITS convergidos (`tol=1e-10`), 1.596 linhas completas com In-Degree, Out-Degree, Upstream, Downstream, PageRank, HITS, Betweenness, $k$-core e Risco Sistêmico. | PASS |
| 2 | Decomposição $k$-core e estrutura núcleo–periferia tabuladas | `kcore_resumo.csv` gerado ($k \in [0, 7]$), revelando escalada monotônica de CVEs de 9,25% ($k=1$) para 46,24% ($k=7$). | PASS |
| 3 | Matriz de correlações de Spearman com $p$-valores e ranking xkcd 2347 | `correlacoes_spearman.csv`, `_pvals.csv`, `top15_centralidades.csv` e `dependencias_ocultas_xkcd2347.csv` gerados e consistentes. | PASS |
| 4 | Inspeção visual de `fig02_top_centralidades` e `fig03_mapa_risco_xkcd2347` | Ambas exportadas em PNG 300 DPI + PDF vetorial e inspecionadas visualmente após refinamento de escala ($\times 10^{-4}$ em Betweenness) e espaçamento de rótulos. | PASS |
