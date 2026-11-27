# Phase 05 Verification: Eixo 3 — Comunidades, Alinhamento Funcional e Homofilia

**Data da verificação:** 2026-11-27
**Resultado geral:** **APROVADA (4/4 critérios atendidos)**

| # | Critério de Sucesso (`ROADMAP.md` / `05-PLAN.md`) | Resultado Observado | Status |
| :---: | :--- | :--- | :---: |
| 1 | Louvain, Greedy Modularity e Label Propagation comparados frente ao modelo nulo | `comunidades_algoritmos.csv` gerado: Louvain $Q = 0{,}5742$ vs. nulo $0{,}3885 \pm 0{,}0018$ ($z = +105{,}6$); cartografia Guimerà–Amaral salva para 1.374 nós. | PASS |
| 2 | Alinhamento funcional via NMI/ARI e tabela de composição por comunidade | NMI $= 0{,}1667$ ($z = +54{,}5, p = 0{,}0050$); `comunidades_resumo.csv` completo com pureza, CVEs e regimes PEP 508. | PASS |
| 3 | Assortatividade de grau e homofilia (domínio, licença, CVEs) com teste de permutação | `homofilia_assortatividade.csv` e `matriz_mistura_licencas.csv` gerados (200 permutações): domínio $r=+0{,}292$ ($p=0{,}005$), licença $r=+0{,}111$ ($p=0{,}005$), CVEs $r=+0{,}020$ ($p=0{,}164$, n.s.). | PASS |
| 4 | Visualizações ForceAtlas2 (`fig10`, `fig11`) e composição (`fig09`) inspecionadas | Todas exportadas em PNG 300 DPI + PDF vetorial; `fig10` e `fig11` limpas e legíveis no núcleo $k \ge 4$ (492 nós); `fig09` refinada e revalidada sem colisão de títulos ou rótulos. | PASS |
