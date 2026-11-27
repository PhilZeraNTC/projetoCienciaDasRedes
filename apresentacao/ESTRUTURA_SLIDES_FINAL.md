# Estrutura da Apresentação Final — Ciência das Redes (01/12/2026)

**Tema:** Resiliência, Vulnerabilidade e Dinâmica Temporal de Queda no Ecossistema Open-Source (PyPI)
**Instituição:** Universidade Tecnológica Federal do Paraná (UTFPR — Campus Curitiba)
**Docente:** Prof. Ricardo Lüders
**Alunos:** Bruno Correa Borges da Silva & Pedro Henrique Vogt Verolla
**Tempo Máximo Oficial:** **8 minutos** (roteiro abaixo calibrado para **7 min 30 s**, com margem segura de 30 s)

> **Guia de montagem manual:** Cada slide abaixo segue rigorosamente a organização sugerida no edital (*Objetivo → Apresentação da Rede → Abordagens → Resultados → Conclusão*), com os **textos enxutos** para colocar na tela, o **arquivo exato de figura** (PNG 300 DPI em `projetoFinal/figuras/`), o **tempo sugerido** e a **fala cronometrada**.

---

## Mapa de Tempo (10 Slides — 7 min 30 s)

| Slide | Seção do Edital | Título | Figura Recomendada | Tempo |
| :---: | :--- | :--- | :--- | :---: |
| 1 | Objetivo | Capa, Motivação e Escopo (incl. Tempo de Queda) | — | 0:30 |
| 2 | Apresentação da Rede | Coleta, Normalização PEP 503/508 e Enriquecimento | Diagrama simples (texto) | 0:45 |
| 3 | Apresentação da Rede | Propriedades Topológicas e Modelos Nulos | `fig01_distribuicao_graus_ccdf.png` | 0:45 |
| 4 | Abordagens + Eixo 1 | Gargalos Estruturais, $k$-Cores e Efeito xkcd 2347 | `fig02_top_centralidades.png` | 0:50 |
| 5 | Resultados — Eixo 1 | Mapa de Risco Sistêmico (Popularidade × Alcance × CVEs) | `fig03_mapa_risco_xkcd2347.png` | 0:35 |
| 6 | Resultados — Eixo 2A | Percolação, *Blast Radius* e Exposição Real a CVEs | `fig04` + `fig05` (ou destaque `fig05`) | 0:50 |
| 7 | Resultados — Eixo 2B | Tempo de Queda (I): Quem Cai na Hora vs. Quem Resiste? | `fig06_instantaneo_vs_retardado.png` | 0:50 |
| 8 | Resultados — Eixo 2B | Tempo de Queda (II): Curvas Temporais e Amortecimento | `fig07_curvas_temporais_queda.png` | 0:50 |
| 9 | Resultados — Eixo 2B | Validação Histórica (OSV.dev) e Paradoxo do *Pinning* | `fig08_validacao_osv_paradoxo_pinning.png` | 0:40 |
| 10 | Resultados — Eixo 3 + Conclusão | Comunidades, Homofilia, Mapa ForceAtlas2 e Conclusões | `fig10` (ou `fig11`) | 0:55 |

*(Dica: se preferir separar o Slide 10 em 2 slides — Slide 10 Comunidades/ForceAtlas2 [0:35] e Slide 11 Conclusão [0:25] — o tempo total continua em 7 min 35 s.)*

---

## Slide 1 — Capa, Motivação e Objetivos `(0:30)`

### Conteúdo na tela
* **Título:** Resiliência, Vulnerabilidade e Dinâmica Temporal de Queda no Ecossistema PyPI
* **Subtítulo:** Uma Análise em Redes Complexas da Cadeia de Suprimentos de Software Python
* **Autores:** Bruno Correa Borges da Silva · Pedro Henrique Vogt Verolla | **Prof. Ricardo Lüders** (UTFPR)
* **3 Perguntas Centrais:**
  1. Quais são os **gargalos invisíveis** (*Efeito xkcd 2347*) e como o risco se concentra no núcleo?
  2. Quão resiliente é o ecossistema sob **ataques direcionados** vs. **falhas aleatórias**?
  3. *(Feedback 03/11)* **Quais dependências caem na hora ($T = 0$), quais resistem inicialmente e quanto tempo a falha demora para se propagar?**

### Roteiro de fala
> *"Boa tarde, professor e colegas. Nosso projeto analisa a cadeia de suprimentos de software do PyPI como uma rede complexa direcionada. Investigamos três eixos integrados: primeiro, os gargalos ocultos que sustentam o ecossistema; segundo, a resiliência sob ataques e — atendendo à sugestão do professor na apresentação da proposta — a **dinâmica temporal de queda**, separando o que cai instantaneamente do que resiste por dias ou meses; e terceiro, a estrutura modular e homofilia do ecossistema."*

---

## Slide 2 — Apresentação da Rede: Construção e Enriquecimento `(0:45)`

### Conteúdo na tela
* **Definição Formal:** Grafo direcionado atribuído $\mathcal{G} = (\mathcal{V}, \mathcal{E})$, onde $u \to v$ significa *"$u$ depende de $v$"* (fluxo de falha no grafo reverso $G^T$: $v \leadsto u$).
* **Coleta & Fechamento Transitivo (APIs públicas, 0 erros 404):**
  * Top **1.500 pacotes** (PyPI BigQuery) + 5 ondas BFS = **1.596 nós válidos**;
  * **$G_{\text{mand}}$:** **3.945 arestas obrigatórias** | **$G_{\text{full}}$:** **8.877 arestas** (+4.932 `extra` internas);
  * Normalização canônica **PEP 503** (zero duplicatas como `typing_extensions` vs. `typing-extensions`).
* **Enriquecimento Multidimensional (Dados Novos):**
  * **PEP 508 (Arestas):** `unpinned` **63,3%** (2.497) · `capped` **32,1%** (1.268) · `pinned` **4,6%** (180);
  * **PyPI Releases:** cadência empírica em **99,6%** dos nós (mediana **30,9 dias**; P10 = 4,2d, P90 = 186,1d);
  * **Licenças (PEP 639):** 96,3% classificadas (91,7% permissivas, 4,6% copyleft);
  * **OSV.dev (Segurança):** **276 nós (17,3%)** com vulnerabilidades; **4.848** registros brutos deduplicados por aliases (PYSEC/GHSA) $\to$ **2.591 CVEs únicas**.

### Roteiro de fala
> *"Partimos dos 1.500 pacotes mais baixados no PyPI via BigQuery e realizamos o fechamento transitivo completo de suas dependências obrigatórias em cinco ondas, chegando a 1.596 nós e 3.945 arestas obrigatórias, sem nenhuma falha de coleta e com normalização PEP 503 para eliminar duplicidades. Enriquecemos cada aresta com o regime de versão PEP 508 — revelando já de saída que 63% das dependências não têm limite superior de versão — e cada nó com cadência real de releases, licenças, domínios e 2.591 vulnerabilidades únicas deduplicadas da base OSV.dev."*

---

## Slide 3 — Propriedades Topológicas e Modelos Nulos `(0:45)`

### Figura a inserir
* **`projetoFinal/figuras/fig01_distribuicao_graus_ccdf.png`** (lado esquerdo ou destaque principal)

### Conteúdo na tela (Tabela enxuta ao lado da figura)
| Métrica ($G_{\text{mand}}$) | Empírico | Erdős–Rényi ($z$) | Config. Model ($z$) |
| :--- | :---: | :---: | :---: |
| LWCC / Caminho médio | **86,1%** / **3,85** | 99,3% / 4,79 ($-80{,}5$) | 87,2% / 3,62 ($+15{,}0$) |
| Clusterização média | **0,1673** | 0,0029 (**+239,1**) | 0,0317 (**+51,6**) |
| Nós em ciclos (SCC $> 1$) | **0,81%** (3 ciclos) | 78,9% (**-68,9**) | 3,66% ($-1{,}9$) |
| Assortatividade (não-dir.) | **-0,1366** | 0,000 ($-9{,}8$) | -0,1367 ($+0{,}02$) |

* **Cauda Pesada (MLE CSN):** $\hat{\gamma}_{\text{in}} = 1{,}98 \pm 0{,}05$ (Gini **0,8025**, $p_{\text{exp}} = 10^{-6}$) vs. $\hat{\gamma}_{\text{out}} = 3{,}43$.
* **Hierarquia:** profundidade máxima de **11 saltos** (`jupyter → ... → attrs`); extras ($G_{\text{full}}$) multiplicam ciclos de 13 para **415 nós (26%)**.

### Roteiro de fala
> *"A distribuição de grau de entrada segue cauda pesada com expoente gama igual a 1,98 e índice de Gini de 0,80, rejeitando categoricamente o decaimento exponencial. Frente aos modelos nulos, o PyPI apresenta clusterização 57 vezes maior que Erdős–Rényi e 5,3 vezes maior que o Configuration Model direcionado, além de suprimir ciclos quase totalmente — apenas 0,81% dos nós em dependências circulares contra 79% numa rede aleatória. Um achado técnico interessante é que a disassortatividade global de -0,137 é reproduzida integralmente pelo Configuration Model, mostrando ser uma disassortatividade estrutural induzida pela cauda pesada."*

---

## Slide 4 — Eixo 1: Gargalos Estruturais, Pontes e Núcleo $k$-Core `(0:50)`

### Figura a inserir
* **`projetoFinal/figuras/fig02_top_centralidades.png`** (tela cheia ou 80% do slide)

### Conteúdo na tela (3 destaques curtos)
* **Concentração extrema:** `typing-extensions` sustenta **602 pacotes (37,7%)** — 258 diretos + 344 indiretos; `idna` tem só 11 diretos mas **310 transitivos (19,4%)**.
* **Efeito xkcd 2347 (Dependências Ocultas):**
  * **`pycparser`:** apenas **$k_{\text{in}} = 1$** (só `cffi`), mas sustenta **195 pacotes (12,2% — amplificação 195×)** e entra no **Top-10 PageRank**;
  * **`mdurl`:** $k_{\text{in}} = 1 \to 58$ dependentes e **1.566 dias (~4,3 anos) sem release**.
* **Núcleo $k$-Core ($k_{\max}=7$):** prevalência de CVEs sobe monotonicamente **5× da periferia ao núcleo** — de **9,3%** ($k=1$) para **46,2%** nos 93 nós do núcleo ($5{,}8\%$ da rede).

### Roteiro de fala
> *"No Eixo 1, contrastar grau de entrada com alcance transitivo revela a dimensão real das dependências ocultas. O caso mais emblemático do efeito xkcd 2347 é o `pycparser`: apenas um pacote o importa diretamente, mas 195 bibliotecas — 12% de todo o PyPI — dependem dele transitivamente, elevando-o ao Top 10 de PageRank. Além disso, a decomposição em k-cores no painel inferior direito mostra uma escalada monotônica de quase cinco vezes no risco: na casca periférica k=1 apenas 9% dos pacotes têm CVEs, mas no núcleo k=7 — menos de 6% da rede — quase metade (46%) já apresentou vulnerabilidades."*

---

## Slide 5 — Eixo 1: Mapa de Risco Sistêmico `(0:35)`

### Figura a inserir
* **`projetoFinal/figuras/fig03_mapa_risco_xkcd2347.png`**

### Conteúdo na tela (2 bullets)
* **Índice de Risco Sistêmico ($R^{\text{sys}} = \sqrt{I_v \cdot F_v}$):** cruza impacto topológico (alcance + PageRank) com fragilidade (CVEs + inatividade).
* **Principais gargalos críticos:** #1 **`urllib3`** (264 dep., 22 CVEs), #2 **`cryptography`** (154 dep., 24 CVEs), **`requests`** (224 dep., 8 CVEs), **`jinja2`** (70 dep., 10 CVEs, 632d sem release) e **`pyasn1`** (84 dep., 9/9 CVEs High/Critical).

### Roteiro de fala
> *"Este mapa cruza popularidade em downloads com alcance transitivo e intensidade de CVEs. Enquanto bibliotecas como `django` e `pillow` acumulam muitas vulnerabilidades mas ficam na periferia de dependência, o canto superior direito concentra os verdadeiros pontos críticos sistêmicos: `urllib3` e `cryptography` lideram o índice de risco composto, combinando alcance de 10% a 17% do ecossistema com mais de 20 CVEs cada."*

---

## Slide 6 — Eixo 2A: Percolação, *Blast Radius* e Exposição a CVEs `(0:50)`

### Figuras a inserir
* **`projetoFinal/figuras/fig04_percolacao_ataques.png`** (topo/esquerda) e **`projetoFinal/figuras/fig05_cascata_blast_radius.png`** (baixo/direita)
*(Se preferir visual mais limpo, use apenas `fig04` no Slide 6A e `fig05` no Slide 6B — ou lado a lado destacando os 3 números abaixo.)*

### Conteúdo na tela
* **Percolação ($R$ de Schneider — 30 MC):**
  * Falhas aleatórias: **$R = 0{,}349$** (colapso só com **74,8%** removidos);
  * Ataque por *In-Degree*: **$R = 0{,}086$** (**4,0× mais frágil**, colapso em **16,0%**);
  * Ataque guiado apenas por CVEs: **$R = 0{,}154$** (**2,3× mais frágil** que o aleatório).
* **Cascata Transitiva (*Greedy Max-Cover*):** **1 nó** derruba **37,8%**; **10 nós (0,63%)** derrubam **51,4%** (**10,9×** mais que falhas aleatórias); **1% (16 nós)** derruba **54,1%**.
* **Exposição Real a CVEs (OSV.dev):** 17,3% têm CVE própria, mas **51,8% (827 nós)** estão expostos em $G_{\text{mand}}$ (**47,2%** a *High/Critical*) e **68,4%** em $G_{\text{full}}$.

### Roteiro de fala
> *"Passando para resiliência: como esperado de uma rede com gama próximo de 2, o PyPI é robusto a falhas aleatórias — índice de Schneider 0,349 — mas quatro vezes mais frágil sob ataque direcionado por grau de entrada, colapsando com apenas 16% dos pacotes removidos. Na cascata transitiva real, comprometer apenas 1% da rede — 16 pacotes escolhidos de forma gulosa — derruba 54% de todo o ecossistema. E o mais concreto: embora apenas 17% dos pacotes tenham CVEs próprias, a rede de dependências propaga essa exposição para 51,8% de todo o ecossistema obrigatório, e 68,4% quando incluímos extras."*

---

## Slide 7 — Eixo 2B (Tempo de Queda I): Quem Cai na Hora vs. Quem Resiste? `(0:50)`

### Figura a inserir
* **`projetoFinal/figuras/fig06_instantaneo_vs_retardado.png`**

### Conteúdo na tela
* **Modelo Temporal Empírico:** cada aresta $(v \to u)$ em $G^T$ recebe latência $\tau_{vu}$ baseada no especificador **PEP 508** e na **cadência real de releases** $\Delta t_{\text{rel}}(u)$:
  * Abertas (`unpinned`; e `capped` em *minor/patch*): **$\tau = 0$ (queda na hora)**;
  * Barreiras (`pinned`; e `capped` em *major*): **$\tau = \frac{1}{2}\Delta t_{\text{rel}}(u)$** (Dijkstra) ou **$\text{Exp}(\Delta t_{\text{rel}}(u))$** (SI estocástico).
* **Cultura por domínio:** *Web & HTTP* = **80% `unpinned`** vs. *Cloud & DevOps* = **44% `unpinned` / 45% `capped` / 11% `pinned`**.
* **Quem cai na hora vs. quem resiste:**
  * *Minor/Patch:* **85%–97%** caem em $T=0$ — **exceção `pydantic-core` (só 5,4%)**, isolado pelo pin exato (`==`) de `pydantic`;
  * *Major:* `numpy` (**83%**) e `typing-extensions` (**67%**) caem na hora, enquanto **`urllib3` (8,0%)** e **`charset-normalizer` (2,2%)** ficam **92%–98% blindados** pelo teto `capped` declarado em `requests`!

### Roteiro de fala
> *"Para responder à questão temporal levantada pelo professor, modelamos o tempo de chegada da queda usando duas informações reais do PyPI: o especificador de versão PEP 508 de cada aresta e o histórico real de intervalo entre releases de cada pacote. Arestas abertas propagam em t igual a zero; arestas cravadas ou com teto de versão retêm a falha até o próximo ciclo de atualização do dependente. O resultado é marcante: em quebras minor ou patch, mais de 90% dos dependentes caem na hora, com exceção do `pydantic-core` — onde apenas 5,4% caem porque o `pydantic` usa pin exato como um fusível. Já em quebras major, o único teto declarado pelo `requests` protege 92% dos dependentes de `urllib3` e 98% dos de `charset-normalizer` contra queda instantânea."*

---

## Slide 8 — Eixo 2B (Tempo de Queda II): Curvas Temporais e Amortecimento `(0:50)`

### Figura a inserir
* **`projetoFinal/figuras/fig07_curvas_temporais_queda.png`**

### Conteúdo na tela
* **Quanto tempo demora (Simulação SI Estocástica — 100 MC/hub, IC 90%):**
  * Hubs abertos (`numpy` 83%, `typing-extensions` 67%): $T_{50} = 0$ dias, $T_{90} \approx 12$ dias;
  * Hubs amortecidos (`urllib3` 8%, `charset-normalizer` 2%): $T_{90}$ sobe para **28–29 dias** (Dijkstra) e **~55 dias** na média estocástica;
  * Fusível rígido (`pydantic-core` 3%): retido até o ciclo de release de `pydantic`, saltando rapidamente entre os dias 8 e 20.
* **Amortecimento por Camada de Saltos (*Filtro Passa-Baixa*):**
  * Queda instantânea Major cai exponencialmente com a profundidade: **71,1% ($h=1$) → 41,4% ($h=2$) → 23,1% ($h=3$) → 16,1% ($h=4$)** (previsto por $p_{\text{unp}}^h \approx 0{,}63^h$);
  * P90 do tempo de chegada sobe de **10,8 dias ($h=1$) → 17,6d ($h=2$) → 28,3d ($h=3$)**.

### Roteiro de fala
> *"Quando simulamos a evolução ao longo dos dias pelo modelo estocástico SI heterogêneo, vemos claramente dois regimes: hubs como `numpy` e `typing-extensions` já rompem mais de dois terços dos seus dependentes no instante zero, atingindo 90% em menos de duas semanas. Já `urllib3` parte de apenas 8% e leva quase dois meses na média estocástica para atingir 90% da cadeia. No painel à direita, observamos um efeito de filtro passa-baixa topológico: cada salto adicional reduz a chance de queda instantânea de 71% no primeiro salto para 41%, 23% e 16%, seguindo quase exatamente a potência da fração de arestas abertas."*

---

## Slide 9 — Validação Histórica (OSV.dev) e o Paradoxo do *Pinning* `(0:40)`

### Figura a inserir
* **`projetoFinal/figuras/fig08_validacao_osv_paradoxo_pinning.png`**

### Conteúdo na tela
* **Exposição Real no PyPI (OSV.dev, $v_{\text{intro}} \neq 0$, $n = 563$):**
  * Mediana de **491 dias (~16 meses)** da introdução ao patch (**464d** em *Críticas*, **640d** em *Altas*);
  * **90%** são corrigidas antes da divulgação pública (mediana $-8$ dias).
* **O Paradoxo do *Pinning*:** travar versões protege contra quebras em $t = 0$, mas **atrasa simetricamente a absorção de correções de segurança**!
  * Caso extremo: **`pyasn1`** (**9/9 CVEs High/Critical**, 84 dependentes) — **92,9% blindado** em $t = 0$, mas paga um **atraso mediano de 102,2 dias (> 3 meses)** para propagar atualizações/patches pela cadeia!

### Roteiro de fala
> *"Cruzando com as datas reais de vulnerabilidades do OSV.dev, descobrimos que CVEs explícitas permanecem ativas por uma mediana de 491 dias antes da correção. E isso expõe o que chamamos de Paradoxo do Pinning: a mesma barreira que protege dependentes contra quedas imediatas retém esses pacotes em versões vulneráveis quando um patch sai. O caso extremo no topo à direita é o `pyasn1`, que tem 9 CVEs de severidade alta ou crítica: 93% de sua cadeia fica protegida em t igual a zero, mas sofre um atraso mediano de 102 dias — mais de três meses — para absorver uma atualização."*

---

## Slide 10 — Eixo 3: Comunidades, Homofilia e Conclusões `(0:55)`

### Figuras a inserir
* **`projetoFinal/figuras/fig10_rede_forceatlas2_comunidades.png`** (ou lado a lado com **`fig11_rede_forceatlas2_risco.png`**)

### Conteúdo na tela
* **Modularidade & Alinhamento:** Louvain encontra **21 comunidades** com **$Q = 0{,}574$** vs. nulo $0{,}389$ (**$z = +105{,}6$**), alinhadas aos domínios PyPI (NMI $z = +54{,}5$).
  * *Cloud/gRPC* (C7) e *OpenTelemetry* (C6): só **20–23% `unpinned`** vs. *Jupyter* (C9): **87% `unpinned`**.
  * Cartografia Guimerà–Amaral: **Hubs Globais** (`typing-extensions` $P_i=0{,}83$, `packaging` $0{,}79$) vs. **Hubs Provinciais** (`numpy` $P_i=0{,}28$, `pytest` $0{,}24$).
* **Homofilia (200 permutações):**
  * **Licença ($r = +0{,}111, p = 0{,}005$):** permissivos evitam copyleft (**2,2%** vs. **11,3%** entre copyleft — barreira legal GPL);
  * **CVEs ($r = +0{,}020, p = 0{,}164$, n.s.):** vulnerabilidades **não ficam isoladas** — permeiam todo o núcleo!
* **Conclusão Prática:** governança de *supply chain* exige monitorar **dependências transitivas ocultas** (`pycparser`, `idna`), adotar **tetos superiores (*capping*)** em bibliotecas-ponte e combinar *pinning* com **automação de patches** (ex.: Dependabot) para neutralizar o Paradoxo do *Pinning*.

### Roteiro de fala
> *"Por fim, no Eixo 3, a detecção por Louvain revela 21 comunidades funcionais altamente modulares — Q igual a 0,574, mais de cem desvios acima do modelo nulo — visíveis neste mapa ForceAtlas2 do núcleo, onde Google Cloud, OpenTelemetry, Data Science e Web se separam nitidamente. Nos testes de permutação, confirmamos homofilia estatisticamente significativa de licenças — bibliotecas permissivas evitam dependências copyleft por cinco vezes, refletindo a barreira legal da GPL —, mas ausência de homofilia para CVEs: pacotes vulneráveis estão espalhados por todo o núcleo, explicando os 52% de exposição global. Concluímos que proteger o ecossistema Python exige auditar gargalos ocultos de segundo e terceiro nível e equilibrar tetos de versão com atualização automatizada de patches. Muito obrigado e estamos abertos a perguntas!"*

---

## Banco de Perguntas Prováveis da Banca (Prof. Ricardo Lüders) e Respostas Rápidas

1. **"Por que usar 1.500 seeds com fechamento transitivo e não apenas uma amostra aleatória do PyPI?"**
   * *Resposta:* Uma amostra aleatória produziria um grafo desconexo de projetos abandonados. Os top 1.500 do BigQuery cobrem o núcleo produtivo real do Python, e o fechamento transitivo (5 ondas, +96 pacotes, 0 erros 404) garante que nenhuma cadeia obrigatória seja truncada artificialmente na fronteira.
2. **"Como vocês garantiram que `typing_extensions` e `typing-extensions` não fossem contados duas vezes?"**
   * *Resposta:* Aplicamos a normalização canônica oficial do Python (**PEP 503**: qualquer sequência de `-`, `_` ou `.` vira um único `-` em minúsculas) em todos os nomes de nós, arestas, downloads e consultas ao OSV.dev, verificada por asserção de zero duplicidades.
3. **"Qual a diferença entre o modelo determinístico (Dijkstra) e o estocástico (SI) no tempo de queda?"**
   * *Resposta:* No Dijkstra, assumimos o tempo médio esperado de espera ($\frac{1}{2}\Delta t_{\text{rel}}$) até a próxima release de cada pacote com barreira; no modelo SI estocástico (100 execuções Monte Carlo por hub), modelamos o intervalo como processo de renovação exponencial com taxa empírica $\lambda_u = 1/\Delta t_{\text{rel}}(u)$, capturando a variabilidade real e gerando bandas de confiança (IC 90%).
4. **"Por que o tempo mediano por salto cai ligeiramente em $h = 5$ na Fig. 7(b)?"**
   * *Resposta:* Viés de sobrevivência/amostra: há apenas $n = 43$ pares no salto $h = 5$ (contra 2.046 em $h = 2$ e 1.066 em $h = 3$), concentrados em sub-ecossistemas de alta cadência de releases (como `pydantic` e `langchain`), além do efeito de caminhos paralelos mais curtos no Dijkstra.
5. **"Por que a disassortatividade de grau não-direcionada não é significativa frente ao Configuration Model ($z = +0{,}02$)?"**
   * *Resposta:* Porque em redes de cauda pesada com $\gamma \approx 2$ sem multiarestas, os hubs necessariamente esgotam conexões entre si e precisam se ligar a nós de baixo grau (*structural cutoff*). O modelo nulo prova que essa disassortatividade é estrutural, enquanto a clusterização ($z = +51{,}6$) e a supressão de ciclos ($z = -68{,}9$ vs. ER) são propriedades arquiteturais genuínas.
6. **"No OSV.dev, vocês contaram a mesma vulnerabilidade duas vezes se ela tinha PYSEC e GHSA?"**
   * *Resposta:* Não — implementamos deduplicação via *Union-Find* nos grafos de aliases (`id` + `aliases`), reduzindo 4.848 registros brutos para exatamente 2.591 vulnerabilidades únicas (eliminando 2.257 duplicatas).
