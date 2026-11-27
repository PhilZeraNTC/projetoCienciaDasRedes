# Phase 04 Verification: Eixo 2 — Resiliência, Cascatas e Dinâmica Temporal de Queda

**Data da verificação:** 2026-11-27
**Resultado geral:** **APROVADA (5/5 critérios atendidos)**

| # | Critério de Sucesso (`ROADMAP.md` / `04-PLAN.md`) | Resultado Observado | Status |
| :---: | :--- | :--- | :---: |
| 1 | Percolação (5 estratégias + 30 MC) e $R$ de ataques $< R$ aleatório | Validado via Union-Find reverso exato: $R_{\text{aleat}} = 0{,}3488 \pm 0{,}0081$ vs. $R_{\text{in-deg}} = 0{,}0864$ (4,0× mais frágil), $R_{\text{PR}} = 0{,}1300$, $R_{\text{CVE}} = 0{,}1536$, $R_{\text{BW}} = 0{,}1620$. | PASS |
| 2 | *Blast Radius* de nó único, cascata acumulada e exposição real a CVEs | `blast_radius_top20.csv`, `cascata_acumulada.csv` (1% Greedy derruba 54,1%) e `exposicao_real_cves.csv` (51,8% expostos em $G_{\text{mand}}$; 68,4% em $G_{\text{full}}$) gerados e consistentes. | PASS |
| 3 | Consistência matemática da decomposição temporal (`instant + delayed == upstream_total`) | Asserções executadas para todos os 25 hubs em ambos os cenários (`minor_patch` e `major`): 100% exatas. | PASS |
| 4 | Monotonicidade das curvas $F(t)$ (Dijkstra + 100 MC SI) e validação OSV.dev | `np.all(np.diff(mean_c) >= -1e-12)` confirmado para todos os hubs; `validacao_historica_osv.csv` e `paradoxo_pinning_hubs_cve.csv` gerados sem NaNs. | PASS |
| 5 | Inspeção visual das 5 figuras (`fig04` a `fig08`, PNG 300 DPI + PDF) | Todas inspecionadas visualmente; `fig06` (espaçamento de legenda), `fig07` (zoom 0–120d + P90 por hop + `pydantic-core`) e `fig08` (escala log p/ acomodar `pyasn1 = 102d`) refinadas e revalidadas sem sobreposição. | PASS |
