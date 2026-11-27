---
gsd_state_version: '1.0'
status: completed
progress:
  total_phases: 6
  completed_phases: 6
  total_plans: 8
  completed_plans: 8
  percent: 100
---

# Project State

## Project Reference

See: `projetoFinal/.planning/PROJECT.md` (updated 2026-11-27)

**Core value:** Análise empiricamente fundamentada, metodologicamente correta e tecnicamente sofisticada da resiliência, vulnerabilidade e dinâmica temporal de queda na rede de dependências do PyPI.
**Current focus:** **PROJETO 100% CONCLUÍDO E VERIFICADO** — todas as 6 fases, 8 planos e 24 requisitos (`DATA`, `TOPO`, `CENT`, `RES`, `TEMP`, `COMM`, `DOC`) entregues e auditados antes dos prazos de 01/12 e 08/12.

## Current Position

Phase: 6 of 6 concluídas (100%)
Plan: 8 of 8 concluídos (`01-01` a `06-02`)
Status: Concluído e pronto para submissão (01/12 slides manuais via Markdown + 08/12 relatório Overleaf via ZIP/LaTeX)
Last activity: 2026-11-27 — Entrega e auditoria integral de `ESTRUTURA_SLIDES_FINAL.md`, `relatorio_latex/main.tex`, `referencias.bib`, `relatorio_latex_overleaf.zip`, `06-SUMMARY.md` e `06-VERIFICATION.md`.

## Progress Overview

| Fase | Nome | Planos | Status |
| :---: | :--- | :---: | :--- |
| 1 | Coleta, Limpeza, Normalização e Enriquecimento | 1/1 | **Concluída (Verificada)** |
| 2 | Caracterização Topológica e Modelos Nulos | 1/1 | **Concluída (Verificada)** |
| 3 | Eixo 1 — Gargalos Estruturais e Centralidades | 1/1 | **Concluída (Verificada)** |
| 4 | Eixo 2 — Resiliência, Cascatas e Tempo de Queda | 2/2 | **Concluída (Verificada)** |
| 5 | Eixo 3 — Comunidades, Homofilia e Visualização | 1/1 | **Concluída (Verificada)** |
| 6 | Estrutura de Slides (01/12) e Relatório LaTeX (08/12) | 2/2 | **Concluída (Verificada)** |

## Entregáveis Finais Prontos para Submissão

1. **Slides (entrega 01/12, máx. 8 min):**
   * Estrutura completa + roteiro cronometrado (7 min 30 s) + Q&A: `projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md`
   * Figuras PNG 300 DPI para inserir nos slides: `projetoFinal/figuras/fig01..fig11.png`
2. **Relatório Escrito (entrega 08/12, Overleaf):**
   * Projeto fonte LaTeX: `projetoFinal/relatorio_latex/main.tex` + `referencias.bib` + `figuras/fig01..fig11.pdf`
   * Pacote ZIP pronto para upload direto no Overleaf: `projetoFinal/relatorio_latex_overleaf.zip` (1.014,7 KB; 36 ambientes, 11/11 figuras, 15/15 refs, 14/14 citações auditadas)
3. **Reprodutibilidade completa:**
   * Dados congelados: `projetoFinal/dados/` (`rede_pypi.graphml`, `nos.csv`, `arestas.csv`, `osv_vulns.csv`)
   * Scripts modulares: `projetoFinal/src/` (`01` a `05` + `estilo_figuras.py`)
   * Tabelas: `projetoFinal/tabelas/` (24 arquivos CSV/JSON)

## Próxima Ação do Usuário

1. Usar `projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md` e `projetoFinal/figuras/*.png` para montar os slides até **01/12/2026**.
2. Subir `projetoFinal/relatorio_latex_overleaf.zip` no Overleaf (*New Project → Upload Project*), compilar (`pdfLaTeX`), revisar o PDF final e submeter até **08/12/2026**.
