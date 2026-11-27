# Guia de Preparação e Apresentação do Tema (03/11)
## Projeto Final: Ciência das Redes — UTFPR (Prof. Ricardo Lüders)

**Tema Escolhido:**  
**Resiliência, Vulnerabilidade e Dinâmica de Cascata no Ecossistema Open-Source (PyPI)**  
*Modelagem em Grafos Direcionados e Análise de Falhas em Cadeia de Suprimentos de Software*

---

### 📁 Arquivos Criados no Diretório `projetoFinal/definicaoProjeto/`

1. **[PROPOSTA_TEMA_PROJETO_FINAL.md](file:///home/philzerantc/Documentos/cienciaDasRedes/projetoFinal/definicaoProjeto/PROPOSTA_TEMA_PROJETO_FINAL.md)**  
   * Documento formal acadêmico e aprofundado com a fundamentação matemática, modelagem do grafo $\mathcal{G} = (\mathcal{V}, \mathcal{E})$, atributos de enriquecimento (CVEs do OSV.dev, downloads e licenças), perguntas de pesquisa e cronograma completo alinhado ao cronograma da disciplina.

2. **[slides_apresentacao_tema.html](file:///home/philzerantc/Documentos/cienciaDasRedes/projetoFinal/definicaoProjeto/slides_apresentacao_tema.html)**  
   * Slides de apresentação prontos em HTML/CSS interativo com tema escuro moderno.
   * **Recursos inclusos:**
     * Cronômetro regressivo/progressivo de **3 minutos exatos** no topo com alerta de cor.
     * Roteiro de fala embutido (basta pressionar a tecla `N` ou clicar em `🎙️ Roteiro de Fala`).
     * Navegação por teclado (Seta Direita / Barra de Espaço para avançar, Seta Esquerda para voltar).
     * Botão **"Exportar PDF"** / atalho `Ctrl + P` para gerar o PDF formatado e enviar diretamente pelo Moodle.

3. **[SLIDES_APRESENTACAO_TEMA.md](file:///home/philzerantc/Documentos/cienciaDasRedes/projetoFinal/definicaoProjeto/SLIDES_APRESENTACAO_TEMA.md)**  
   * Versão textual estruturada dos slides e o script de orador calibrado para 2 minutos e 45 segundos, garantindo cumprimento estrito da regra de 3 minutos.

4. **[prototipo_coleta_amostra.py](file:///home/philzerantc/Documentos/cienciaDasRedes/projetoFinal/definicaoProjeto/prototipo_coleta_amostra.py)**  
   * Script em Python já testado que baixa dados reais do PyPI, monta o grafo direcionado e calcula métricas topológicas (Grau de Entrada, PageRank, Componentes Conexos).
   * **Execução validada:** gerou 145 nós e 203 arestas em poucos segundos.

5. **[amostra_rede_pypi.graphml](file:///home/philzerantc/Documentos/cienciaDasRedes/projetoFinal/definicaoProjeto/amostra_rede_pypi.graphml)**  
   * Arquivo GraphML exportado pelo protótipo, pronto para ser aberto no Gephi ou inspecionado no NetworkX.

---

### ⏱️ Roteiro Cronometrado para a Apresentação de 3 Minutos

| Slide | Duração | Foco Principal |
| :---: | :---: | :--- |
| **1. Título & Contexto** | ~30s | Efeito "xkcd 2347", dependência de bibliotecas open-source e fragilidade de supply chain. |
| **2. Estrutura da Rede** | ~45s | Grafo direcionado ($A \to B$), $> 1.000$ nós, enriquecimento com dados de CVEs (OSV.dev), downloads e licenças. |
| **3. Coleta dos Dados** | ~45s | Viabilidade garantida: APIs públicas e gratuitas do PyPI e deps.dev. Protótipo funcional demonstrado. |
| **4. O que Vamos Estudar** | ~50s | PageRank/Betweenness/K-cores, simulações de ataques direcionados vs. falhas aleatórias e cascatas, detecção de comunidades Louvain. |
| **5. Conclusão** | ~10s | Relevância prática, cronograma e espaço para feedback do professor. |
