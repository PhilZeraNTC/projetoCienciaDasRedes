# Proposta de Projeto Final — Ciência das Redes (2026/2)
## Resiliência, Vulnerabilidade e Dinâmica de Cascata no Ecossistema de Software Open-Source (PyPI)

**Instituição:** Universidade Tecnológica Federal do Paraná (UTFPR)
**Disciplina:** Ciência das Redes
**Docente:** Prof. Ricardo Lüders
**Alunos:** Bruno Correa Borges da Silva e Pedro Henrique Vogt Verolla
**Data da Apresentação da Proposta:** 03/11
**Apresentação Final:** 01/12 e 08/12 | **Relatório Final:** 08/12

---

## 1. Introdução e Contexto da Rede

O ecossistema de software moderno sustenta-se sobre uma teia invisível de dependências de código aberto (*open-source*). Milhões de aplicações corporativas, pipelines de inteligência artificial e serviços web confiam cegamente em pacotes públicos hospedados em repositórios centrais como o **Python Package Index (PyPI)**. 

No entanto, essa interdependência extrema cria fragilidades estruturais críticas:
1. **O "Efeito xkcd 2347":** Pacotes fundamentais, mantidos muitas vezes por poucos desenvolvedores voluntários, tornam-se nós centrais (*single points of failure*) para milhares de outros projetos.
2. **Propagação de Vulnerabilidades e Riscos de Cadeia de Suprimentos (*Supply Chain Attacks*):** A injeção de código malicioso ou uma falha de segurança em um nó com alta centralidade de intermediação ou alto *In-degree* cascateia instantaneamente por todo o grafo transitivo de dependências (como visto historicamente em incidentes como *Log4j*, *event-stream* e *xz-utils*).
3. **Resiliência e Percolação:** Como o ecossistema se comporta sob a remoção aleatória de pacotes (falhas normais de manutenção) versus a remoção direcionada de pacotes vitais (ataques adversariais ou quebra de retrocompatibilidade)?

O objetivo deste projeto é modelar, enriquecer e analisar a **Rede Direcionada de Dependências de Software do PyPI**, investigando a sua arquitetura topológica, hierarquia de centralidade, modularidade funcional e, principalmente, a sua **resiliência frente a simulações de ataques direcionados e falhas em cascata**.

---

## 2. Modelagem Formal do Grafo ($\mathcal{G}$)

A rede será modelada como um grafo direcionado e atribuído:

$$\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{X}_{\mathcal{V}}, \mathcal{W}_{\mathcal{E}})$$

### 2.1. Nós ($\mathcal{V}$)
* Cada nó $u \in \mathcal{V}$ representa um pacote de software registrado no PyPI.
* **Escopo e Amostragem:** O grafo conterá entre **$1.000$ e $3.000$ pacotes** (cumprindo amplamente o requisito de $>100$ nós), selecionados a partir do ranking oficial de downloads do PyPI (BigQuery / *Top PyPI Packages*), complementados pelo fechamento transitivo de suas dependências essenciais (com foco no ecossistema de Engenharia de Software, Ciência de Dados e Inteligência Artificial).

### 2.2. Arestas ($\mathcal{E}$)
* Uma aresta direcionada $(u, v) \in \mathcal{E}$ existe se o pacote $u$ depende explicitamente do pacote $v$ ($u \longrightarrow v$).
* O sentido da aresta indica a direção do fluxo de dependência: se $v$ falha ou torna-se indisponível, $u$ é diretamente impactado.

### 2.3. Enriquecimento de Dados (Atributos dos Nós $\mathcal{X}_{\mathcal{V}}$)
Para atender ao requisito mandatório de **"Enriquecer uma rede disponível com informações novas"**, cada nó $u$ será enriquecido com metadados multidimensionais de saúde, manutenção e segurança:
1. **Popularidade e Adoção:** Volume mensal de downloads no PyPI (escala logarítmica).
2. **Vulnerabilidades Conhecidas:** Contagem e severidade de CVEs registradas no banco de dados aberto da *Open Source Vulnerabilities* (OSV.dev / GitHub Security Advisory).
3. **Maturidade e Manutenção:**
   * Data de criação e data da última versão publicada no PyPI.
   * Licença de software (Permissiva: MIT, Apache, BSD vs. Copyleft: GPL, AGPL vs. Proprietária/Desconhecida).
   * Indicador de manutenção ativa (tempo desde a última release).
4. **Domínio de Aplicação:** Classificadores temáticos oficiais do PyPI (*Topic Classifiers*, e.g., `Scientific/Engineering`, `Internet/WWW`, `Software Development`).

---

## 3. Coleta e Obtenção dos Dados (Viabilidade Garantida)

A coleta será automatizada via scripts em Python utilizando APIs públicas e repositórios abertos, **sem qualquer necessidade de autenticação paga, chaves de API restritivas ou técnicas frágeis de web scraping**:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        FLUXO DE COLETA DE DADOS                        │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Seleção dos Pacotes Iniciais (Seeds)                                │
│    • Fonte: Dataset público consolidado do PyPI BigQuery               │
│      (hugovk/top-pypi-packages - Top 1.000 a 5.000 pacotes mais baixados)│
│                                                                        │
│ 2. Extração de Dependências e Metadados Básicos                        │
│    • Fonte: API REST oficial e gratuita do PyPI (pypi.org/pypi/{pkg}/json)│
│    • Extração: requires_dist, author, license, release_date, summary   │
│                                                                        │
│ 3. Enriquecimento com Dados de Segurança e Vulnerabilidades            │
│    • Fonte: API Google Open Source Insights (deps.dev) & OSV.dev       │
│    • Extração: Advisory Keys (CVEs), Scorecard de Segurança da OpenSSF│
│                                                                        │
│ 4. Consolidação e Construção do Grafo                                  │
│    • Exportação estruturada para NetworkX (.gml / .graphml / .csv)     │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 4. O que Pretendemos Estudar na Rede (Perguntas de Pesquisa & Métricas)

### Pergunta 1: Quais são os nós estruturais críticos da infraestrutura de software?
* **Métricas:**
  * *In-Degree* ($k_{in}$): Pacotes mais importados diretamente.
  * *PageRank Direcionado:* Mede a importância recursiva de um pacote (um pacote é crítico se pacotes importantes dependem dele).
  * *Betweenness Centrality* direcionada: Identificação de bibliotecas "ponte" que conectam subecossistemas distintos.
  * *K-Core Decomposition:* Identificação do *core* topológico do ecossistema e caracterização da estrutura núcleo-periferia (*Core-Periphery*).
* **Hipótese:** Um conjunto ínfimo de pacotes utilitários de baixo nível (e.g., compiladores, abstrações de rede e empacotamento) concentra uma parcela desproporcional da centralidade do ecossistema, funcionando como gargalos invisíveis.

### Pergunta 2: Quão resiliente é o ecossistema sob ataques direcionados vs. falhas aleatórias?
* **Simulação de Percolação e Cascatas de Falhas:**
  * *Falha Aleatória (Robustez a Falhas):* Remoção progressiva de nós aleatórios simulando abandono comum de código.
  * *Ataque Direcionado (Vulnerabilidade Intencional):* Remoção sequencial de nós com base em:
    1. Maior In-Degree ($k_{in}$);
    2. Maior PageRank;
    3. Maior Betweenness Centrality;
    4. Maior número de vulnerabilidades conhecidas (CVEs).
* **Métricas de Impacto:**
  * Fração do Maior Componente Conexo (*Largest Weakly/Strongly Connected Component* - LCC).
  * *Cascade Blast Radius:* Quantidade total de pacotes no grafo que deixam de funcionar (quebra de dependência transitiva) após a queda de um único pacote pivô.
  * Ponto crítico de percolação ($f_c$).

### Pergunta 3: O ecossistema se auto-organiza em comunidades funcionais coerentes?
* **Análise de Comunidades:**
  * Aplicação de algoritmos de detecção de comunidades (Louvain, Leiden e Infomap).
  * Comparação das partições estruturais encontradas com os tópicos declarados (*Topic Classifiers* do PyPI).
  * Avaliação de homofilia e assortatividade de licenças: pacotes com licenças permissivas tendem a se conectar apenas entre si ou há miscigenação de licenças?

---

## 5. Cronograma e Entregas

| Etapa | Data Limite | Descrição e Entregáveis |
| :--- | :---: | :--- |
| **Apresentação do Tema** | **03/11** | Apresentação em slides (3 min) contextualizando a rede, a coleta dos dados e as perguntas de pesquisa. Validação com o Prof. Ricardo Lüders. |
| **Pipeline de Coleta e Enriquecimento** | **10/11** | Script automatizado de download dos top pacotes, extração de dependências e enriquecimento com vulnerabilidades OSV. Grafo salvo em `.graphml`. |
| **Análise Topológica e Centralidades** | **17/11** | Cálculo de distribuições de grau, PageRank, Betweenness, decomposição em K-Cores e detecção de comunidades. |
| **Simulações de Falhas e Cascatas** | **24/11** | Implementação dos algoritmos de percolação e simulação de ataques direcionados vs. aleatórios. Geração de curvas de quebra de componentes. |
| **Preparação dos Slides Finais** | **01/12** | Entrega e apresentação final do projeto (tempo máximo de 8 min). |
| **Relatório Final Escrito** | **08/12** | Entrega do relatório técnico estruturado (Jupyter Notebook / PDF) com código reprodutível, visualizações de alta qualidade e interpretação dos resultados. |

---

## 6. Diferenciais e Critérios de Avaliação

* **Corretude:** Modelagem precisa de grafo direcionado com tratamento de dependências transitivas e cíclicas.
* **Clareza e Organização:** Pipeline modular em Python (`pandas`, `networkx`, `matplotlib`, `seaborn`) com exportação padronizada.
* **Sofisticação:** Combinação de métricas estruturais avançadas (PageRank, K-Core, Louvain) com modelos dinâmicos de quebra de rede (simulação de cascata de falhas e percolação).
* **Enriquecimento Real:** Integração inédita de topologia de dependências com métricas de vulnerabilidades de segurança (CVEs do OSV.dev) e métricas de manutenção.
