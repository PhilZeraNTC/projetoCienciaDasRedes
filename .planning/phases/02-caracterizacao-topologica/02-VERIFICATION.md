# Phase 02 Verification: Caracterização Topológica e Modelos Nulos

**Data da verificação:** 2026-11-27
**Resultado geral:** **APROVADA (4/4 critérios atendidos)**

| # | Critério de Sucesso (`ROADMAP.md` / `02-PLAN.md`) | Resultado Observado | Status |
| :---: | :--- | :--- | :---: |
| 1 | `metricas_topologicas.csv` e `comparacao_modelos_nulos.csv` gerados sem NaNs inesperados | Ambos gerados completos (`G_mand` e `G_full`, 20 realizações ER + 20 Configuration Model via Maslov–Sneppen preservando exatamente $(k_{in}, k_{out})$). | PASS |
| 2 | Verificação explícita de DAG vs. ciclos e profundidade máxima da cadeia | Confirmado em `ciclos_e_cadeia_longa.json`: 3 SCCs (13 nós = 0,81%) em $G_{\text{mand}}$, cadeia máxima de 11 saltos (`jupyter → ... → attrs`). | PASS |
| 3 | Ajuste MLE de lei de potência (CSN) + teste de Vuong salvos em `ajuste_lei_potencia.csv` | $\hat{\gamma}_{\text{in}} = 1{,}98 \pm 0{,}05$ ($p_{\text{exp}} = 10^{-6}$), $\hat{\gamma}_{\text{out}} = 3{,}43 \pm 0{,}31$; KS auditados. | PASS |
| 4 | Inspeção visual de `fig01_distribuicao_graus_ccdf.png` e `.pdf` | Inspecionada visualmente após refinamento de posicionamento em escada; zero colisão de rótulos ou legendas, alta nitidez (300 DPI + PDF vetorial). | PASS |
