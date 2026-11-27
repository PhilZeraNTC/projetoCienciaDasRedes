# Estrutura de Slides — Apresentação da Definição do Tema (03/11)
## Disciplina: Ciência das Redes — UTFPR | Prof. Ricardo Lüders
**Tempo Máximo:** 3 minutos (rigoroso)  
**Alunos:** Bruno Correa Borges da Silva e Pedro Henrique Vogt Verolla  

---

### Visão Geral da Apresentação (3 minutos)
* **Slide 1 (30s):** Título, Integrantes e Contextualização do Problema
* **Slide 2 (45s):** A Rede e o Enriquecimento de Dados
* **Slide 3 (45s):** Metodologia e Viabilidade da Coleta
* **Slide 4 (50s):** O Que Vamos Estudar (Perguntas de Pesquisa e Simulações)
* **Slide 5 (10s):** Conclusão e Próximos Passos (Espaço para Validação com o Professor)

---

## Slide 1: Título e Contexto
### Título: Resiliência, Vulnerabilidade e Dinâmica de Cascata no Ecossistema Open-Source (PyPI)
* **Subtítulo:** Modelagem em Grafos Direcionados e Análise de Falhas em Cadeia de Suprimentos de Software
* **Contexto:**
  * O ecossistema moderno de software apoia-se em milhares de bibliotecas interdependentes.
  * O "Efeito xkcd 2347": nós utilitários mantidos por poucas pessoas tornam-se pilares críticos globais.
  * Falhas de segurança (e.g., incidentes históricos como *Log4j*, *event-stream* e *xz-utils*) propagam-se instantaneamente pelo grafo transitivo.

> **Roteiro de Fala (30 segundos):**  
> *"Boa tarde, professor. Nosso projeto final investiga a topologia e a resiliência do ecossistema de software Python no PyPI. Hoje, praticamente todo sistema corporativo e pipeline de Inteligência Artificial depende de centenas de pacotes open-source interligados. Nosso objetivo é modelar essa rede como um grafo direcionado e responder: quão vulnerável é esse ecossistema a falhas e ataques na cadeia de suprimentos?"*

---

## Slide 2: Introdução da Rede & Enriquecimento de Dados
### Modelagem Formal ($\mathcal{G} = (\mathcal{V}, \mathcal{E})$):
* **Nós ($\mathcal{V}$):** Pacotes de software no PyPI ($N \approx 1.500$ nós, muito superior ao mínimo de 100 nós exigido).
* **Arestas Direcionadas ($\mathcal{E}$):** $A \longrightarrow B$ indica que o pacote $A$ depende do pacote $B$.
* **Enriquecimento com Novos Dados (Atributos dos Nós):**
  * **Volume de Downloads:** Extraído dos logs públicos do PyPI BigQuery (métrica de adoção real).
  * **Vulnerabilidades de Segurança:** Histórico de CVEs e alertas via OSV.dev (Open Source Vulnerabilities).
  * **Maturidade e Governança:** Tipo de licença (permissiva vs. copyleft) e indicador de manutenção ativa.
  * **Domínio de Aplicação:** Classificadores temáticos oficiais (Data Science/IA, Web, Utilitários).

> **Roteiro de Fala (45 segundos):**  
> *"Nossa rede será composta por mais de mil pacotes centrais do PyPI, onde os nós são as bibliotecas e as arestas direcionadas representam dependências diretas de código: se A depende de B, há uma aresta de A para B. Para enriquecer a rede com informações novas, conforme solicitado nas diretrizes da disciplina, associaremos a cada nó dados de segurança pública da base OSV.dev com histórico de vulnerabilidades CVEs, volume mensal de downloads reais via BigQuery e tipo de licença de software."*

---

## Slide 3: Coleta e Obtenção dos Dados (100% Gratuita e Aberta)
### Pipeline Automatizado em Python:
1. **Seleção da Amostra (Seeds):**
   * Ranking oficial dos pacotes mais baixados do ecossistema Python (*Top PyPI Packages* / PyPI BigQuery).
2. **Extração das Dependências:**
   * API REST oficial do PyPI (`https://pypi.org/pypi/{pkg}/json`), pública e livre de restrições ou bloqueios.
3. **Extração de Vulnerabilidades e Métricas:**
   * API aberta da Google Open Source Insights (`deps.dev`) e `OSV.dev`.
4. **Construção do Grafo:**
   * Biblioteca `networkx` e armazenamento estruturado em `.graphml`.
   * **Viabilidade testada:** Protótipo já executado com sucesso e sem gargalos de coleta.

> **Roteiro de Fala (45 segundos):**  
> *"A coleta é totalmente viável, reprodutível e não depende de web scraping frágil nem de APIs pagas. Utilizamos os dados consolidados do PyPI BigQuery para selecionar os pacotes de maior impacto, consultamos a API oficial aberta do PyPI para mapear as dependências e integramos via API da deps.dev as vulnerabilidades registradas. Já validamos o pipeline com um script protótipo funcional em Python que extrai o grafo em formato GraphML."*

---

## Slide 4: O Que Pretendemos Estudar na Rede
### Três Eixos Centrais de Investigação:
1. **Centralidades e Gargalos Ocultos:**
   * *PageRank Direcionado*, *In-Degree* e *Betweenness Centrality*: Identificar pacotes estruturais de baixo nível que suportam a maior carga do ecossistema.
   * *Decomposição em K-Cores*: Descobrir o núcleo duro (*Core-Periphery*) da infraestrutura Python.
2. **Simulação de Falhas e Cascatas (Resiliência):**
   * Comparação experimental: **Falhas Aleatórias** (descontinuação natural de pacotes) versus **Ataques Direcionados** (remoção de nós por maior grau, maior PageRank ou nós com CVEs críticas).
   * Medição do colapso do Maior Componente Conexo (LCC) e raio de quebra transitiva (*blast radius*).
3. **Detecção de Comunidades e Homofilia:**
   * Algoritmos Louvain/Leiden para identificar clusters funcionais (IA/ML vs. Web vs. DevOps) e analisar se há incompatibilidade ou homofilia por tipo de licença de software.

> **Roteiro de Fala (50 segundos):**  
> *"O que vamos estudar nesta rede abrange três pilares fundamentais de Ciência das Redes: primeiro, análise de centralidade e K-cores para encontrar os nós mais críticos e invisíveis da infraestrutura; segundo, simulações de robustez e falhas em cascata, comparando o que acontece quando nós caem aleatoriamente versus ataques direcionados aos hubs ou a pacotes vulneráveis, medindo o encolhimento do maior componente conexo; e terceiro, detecção de comunidades para entender a modularidade funcional entre áreas como Machine Learning e Desenvolvimento Web."*

---

## Slide 5: Conclusão e Validação
### Resumo e Entregas:
* Rede com mais de 1.000 nós e dependências reais;
* Enriquecimento com dados de vulnerabilidades (CVEs) e downloads;
* Simulações avançadas de robustez topológica e falhas em cascata;
* Código limpo e reprodutível em Jupyter Notebook para a entrega final de 08/12.

> **Roteiro de Fala (10 segundos):**  
> *"Em resumo, o trabalho traz uma aplicação prática e matematicamente sólida de redes complexas para segurança de software. Estamos à disposição para tirar dúvidas e validar o tema com o senhor. Obrigado!"*
