# Resiliência, Vulnerabilidade e Dinâmica Temporal de Queda no Ecossistema Open-Source (PyPI)

Projeto Final da disciplina de **Ciência das Redes** — **UTFPR (Campus Curitiba)**  
**Docente:** Prof. Ricardo Lüders  
**Autores:** Bruno Correa Borges da Silva & Pedro Henrique Vogt Verolla  

---

## Visão Geral

Este repositório reúne a coleta, modelagem em grafos direcionados, simulações de resiliência/cascata, análise temporal de propagação de quedas (PEP 508 + cadência real de *releases* + OSV.dev), detecção de comunidades, figuras de alta resolução, roteiro da apresentação e relatório final em LaTeX (Overleaf) sobre a cadeia de suprimentos de software do **Python Package Index (PyPI)**.

### Principais Achados Empíricos
* **Rede coletada (100% reprodutível):** **1.596 pacotes** (top 1.500 do PyPI BigQuery + 96 via fechamento transitivo obrigatório, normalizados via **PEP 503**), **3.945 arestas obrigatórias** ($G_{\text{mand}}$) e **4.932 extras** ($G_{\text{full}}$), enriquecidos com **2.591 CVEs únicas** (OSV.dev) e cadência empírica de *releases* (**99,6%** de cobertura; mediana **30,9 dias**).
* **Topologia e Modelos Nulos:** grau de entrada com cauda ultrapesada ($\hat{\gamma}_{\text{in}} = 1{,}98 \pm 0{,}05$, Gini $0{,}8025$), clusterização **57×** Erdős–Rényi ($z=+239{,}1$) e **5,3×** *Configuration Model* ($z=+51{,}6$), quase acíclica ($0{,}81\%$ em ciclos) e cadeia obrigatória máxima de **11 saltos** (`jupyter → ... → attrs`).
* **Gargalos Estruturais e Efeito xkcd 2347:** `typing-extensions` sustenta **37,7% (602 pacotes)**; `pycparser` possui apenas $k_{\text{in}}=1$, mas sustenta **195 pacotes (12,2% — amplificação 195×)**; prevalência de CVEs cresce monotonicamente **5×** da periferia ($k=1$: 9,3%) ao núcleo ($k_{\max}=7$: 46,2%).
* **Resiliência e Exposição Real:** $4{,}0\times$ mais frágil sob ataque por grau de entrada ($R = 0{,}086$) do que sob falhas aleatórias ($R = 0{,}349$); apenas **1% dos nós (16 pacotes)** derruba **54,1%** da rede em cascata; **51,8%** do ecossistema obrigatório está exposto a CVEs reais no OSV.dev (**68,4%** com extras).
* **Dinâmica Temporal de Queda e Paradoxo do *Pinning*:** **63,3%** das arestas obrigatórias são `unpinned` (queda instantânea $T=0$); quebras *minor/patch* derrubam **85%–97%** na hora (exceto `pydantic-core`: **5,4%**, protegido por *exact pin*); em quebras *major*, tetos `capped` em `requests` blindam **92%–98%** dos dependentes de `urllib3` e `charset-normalizer`, com amortecimento exponencial por saltos ($71\% \to 41\% \to 23\% \to 16\%$). Em contrapartida, o *pinning* atrasa correções de segurança (`pyasn1`: 9/9 CVEs *High/Critical*, 92,9% protegido em $t=0$ ao custo de **102,2 dias** de atraso mediano).
* **Comunidades e Homofilia:** 21 comunidades Louvain ($Q = 0{,}574$, $z = +105{,}6$), homofilia legal de licenças ($r = +0{,}111, p = 0{,}005$) e dispersão não-homofílica de vulnerabilidades ($p = 0{,}164$).

---

## Estrutura do Repositório

```text
.
├── .planning/                  # Documentação completa de fases, requisitos, roadmap, sumários e verificações
├── src/                        # Pipeline modular em Python (01 a 05 + estilo_figuras.py)
├── dados/                      # Snapshot congelado da rede (GraphML, CSVs e OSV.dev)
├── tabelas/                    # 24 tabelas CSV/JSON com todas as métricas e simulações
├── figuras/                    # 11 figuras finais (PNG 300 DPI + PDF vetorial)
├── apresentacao/               # Estrutura completa dos slides finais (Markdown, 8 min)
├── relatorio_latex/            # Código-fonte LaTeX (main.tex, referencias.bib e figuras PDF)
├── relatorio_latex_overleaf.zip# Pacote pronto para upload direto no Overleaf
├── definicaoProjeto/           # Materiais da proposta inicial (03/11)
└── trabalhoRL.pdf              # Edital oficial da disciplina
```

## Reprodutibilidade

Todos os scripts operam de forma determinística sobre os dados congelados em `dados/` (Python 3.12+ com `networkx`, `pandas`, `numpy`, `scipy`, `matplotlib`, `fa2_modified`, `httpx`, `packaging`):

```bash
python src/01_coleta_enriquecimento.py      # Coleta (opcional — snapshot já congelado em dados/)
python src/02_analise_topologica.py         # Topologia, MLE Clauset-Shalizi-Newman e modelos nulos
python src/03_centralidades_gargalos.py     # Centralidades, k-cores e risco sistêmico (xkcd 2347)
python src/04a_percolacao_cascatas.py       # Percolação, Blast Radius e exposição real a CVEs
python src/04b_dinamica_temporal_queda.py   # Tempo de queda (PEP 508, Dijkstra, SI e OSV.dev)
python src/05_comunidades_homofilia.py      # Louvain, Guimerà-Amaral, homofilia e ForceAtlas2
```
