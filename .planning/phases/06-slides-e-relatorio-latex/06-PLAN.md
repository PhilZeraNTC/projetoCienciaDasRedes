# Phase 06 Plan: Estrutura dos Slides (01/12) e Relatório Final em LaTeX (08/12)

**Fase:** 6 de 6 (2 planos internos: `06-01` prioritário para 01/12 e `06-02` para 08/12)
**Depende de:** Fases 1 a 5 concluídas (todas as tabelas em `projetoFinal/tabelas/` e figuras em `projetoFinal/figuras/`)
**Requisitos:** `DOC-01`, `DOC-02`, `DOC-03`

---

## 1. Objetivo
Transformar todos os resultados empíricos das Fases 1–5 nos dois entregáveis finais exigidos pelo edital (`projetoFinal/trabalhoRL.pdf`) nos formatos escolhidos pelo usuário:
1. **Estrutura completa de slides em Markdown** para montagem manual e apresentação de **8 minutos** (entrega dos slides: **01/12/2026**);
2. **Projeto LaTeX completo (`.tex`) pronto para compilação direta no Overleaf** para o relatório escrito final (entrega: **08/12/2026**).

---

## 2. Plano `06-01`: Estrutura de Apresentação em Markdown (Entrega 01/12) (`DOC-01`, `DOC-02`)
* **Arquivo alvo:** `projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md`
* **Alinhamento rigoroso com o edital (`trabalhoRL.pdf`):**
  1. **Objetivo do trabalho** (contexto *supply chain*, efeito *xkcd 2347* e incorporação da análise de tempo de queda pedida pelo professor);
  2. **Apresentação da rede** (pipeline de coleta, normalização PEP 503, enriquecimento BigQuery + PyPI + OSV.dev, propriedades estruturais + modelos nulos);
  3. **Abordagens utilizadas** (os 3 eixos: centralidades/$k$-cores, percolação + modelo temporal PEP 508/Dijkstra/SI, comunidades Louvain + homofilia);
  4. **Resultados principais** (seleção enxuta das figuras mais impactantes: `fig01`, `fig03`, `fig04/05`, `fig06/07`, `fig08`, `fig10` — com os números exatos extraídos das tabelas CSV);
  5. **Conclusão e implicações práticas** (síntese dos achados, paradoxo do *pinning* e recomendações de engenharia).
* Incluir para cada slide: título sugerido, 3–4 bullets curtos para o slide, indicação exata do arquivo de figura a inserir, destaque visual sugerido e **roteiro de fala cronometrado** somando **7 min 30 s** (margem de segurança para o limite de 8 min), além de bloco de **possíveis perguntas da banca/professor com respostas prontas**.

---

## 3. Plano `06-02`: Relatório Escrito em LaTeX para Overleaf (Entrega 08/12) (`DOC-01`, `DOC-03`)
* **Diretório alvo:** `projetoFinal/relatorio_latex/`
  * `main.tex` — documento principal autocontido, usando apenas pacotes nativos do Overleaf (`babel[brazil]`, `amsmath`, `amssymb`, `booktabs`, `graphicx`, `hyperref`, `float`, `subcaption`, `xcolor`, `geometry`, `microtype`, `natbib` ou `biblatex`), pronto para subir como ZIP no Overleaf e compilar em 1 clique sem erros.
  * `referencias.bib` — referências acadêmicas reais e verificadas (Barabási/Newman, Clauset-Shalizi-Newman 2009, Schneider et al. 2011 sobre robustez $R$, Guimerà-Amaral 2005 sobre coeficiente de participação, Blondel et al. 2008 Louvain, Decan et al. 2019 sobre evolução de redes de dependências de software, PEP 503/508, OSV.dev).
  * `figuras/` — cópia limpa das figuras selecionadas em PDF vetorial/PNG 300 DPI referenciadas por caminho relativo (`figuras/figXX...`) para que o ZIP do Overleaf funcione sem ajuste de caminhos.
* **Estrutura seletiva e rigorosa do `main.tex` (conforme edital):**
  1. Resumo e Introdução;
  2. Descrição da Rede Estudada e Propriedades Estruturais (incluindo coleta, normalização PEP 503, enriquecimento e comparação com modelos nulos);
  3. Metodologia e Técnicas Utilizadas (formulações matemáticas claras para centralidades, percolação, modelo temporal de queda PEP 508 + Dijkstra/SI e comunidades/homofilia);
  4. Resultados e Discussão (subseções dedicadas a cada eixo + destaque especial para a análise temporal de queda e o paradoxo do *pinning* validado no OSV.dev);
  5. Conclusão e Trabalhos Futuros.

## 4. Critérios de Verificação (`06-VERIFICATION.md`)
1. Auditoria cruzada de consistência: **100% dos números** citados em `ESTRUTURA_SLIDES_FINAL.md` e `main.tex` batem exatamente com os CSVs de `projetoFinal/tabelas/`.
2. Verificação de todas as referências `\ref{...}`, `\cite{...}` e `\includegraphics{...}` em `main.tex` (zero arquivos de imagem ausentes, zero chaves de citação quebradas; se `pdflatex` estiver instalado no ambiente, testar compilação real).
3. Atualizar `STATE.md`, `ROADMAP.md` e `REQUIREMENTS.md` marcando o projeto como concluído (`100%`).
