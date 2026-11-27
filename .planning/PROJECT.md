# Projeto Final — Resiliência, Vulnerabilidade e Dinâmica Temporal de Queda no Ecossistema Open-Source (PyPI)

## 1. O Que É Este Projeto

Este é o projeto final da disciplina de **Ciência das Redes** da **Universidade Tecnológica Federal do Paraná (UTFPR — Campus Curitiba)**, ministrada pelo **Prof. Ricardo Lüders**, desenvolvido por **Bruno Correa Borges da Silva** e **Pedro Henrique Vogt Verolla** (semestre 2026/2).

O projeto modela, enriquece e analisa a **rede direcionada de dependências de software do Python Package Index (PyPI)** como um sistema complexo, investigando:
1. **Arquitetura topológica e gargalos estruturais** (*Efeito xkcd 2347*: bibliotecas centrais e invisíveis que sustentam o ecossistema);
2. **Resiliência frente a falhas aleatórias e ataques direcionados** (percolação clássica e impacto transitivo / *Cascade Blast Radius*);
3. **Dinâmica temporal de queda** (feedback explícito do Prof. Ricardo Lüders na validação de 03/11): quais dependências causam impacto **instantâneo ($t = 0$)**, quais **não são afetadas instantaneamente** (protegidas por *pinning*, teto de versão ou condicionalidade) e **quanto tempo (em dias)** a falha leva para atingir os dependentes quando um pacote-chave cai;
4. **Organização modular e homofilia** (detecção de comunidades funcionais, alinhamento com domínios oficiais do PyPI e homofilia de grau, licenças e vulnerabilidades).

## 2. Valor Central (*Core Value*)

> Produzir uma análise empiricamente fundamentada, metodologicamente correta e tecnicamente sofisticada da cadeia de suprimentos do PyPI — integrando topologia, segurança (CVEs reais) e dinâmica temporal de propagação de falhas — que responda com rigor científico às perguntas de pesquisa e maximize os quatro critérios do docente: **Corretude, Clareza e Organização, Sofisticação das Análises e Interpretação dos Resultados**.

## 3. Contexto Acadêmico, Prazos e Entregáveis

* **Edital oficial:** `projetoFinal/trabalhoRL.pdf`
* **Proposta aprovada em 03/11:** `projetoFinal/definicaoProjeto/PROPOSTA_TEMA_PROJETO_FINAL.md` e `projetoFinal/definicaoProjeto/Apresentação do Projeto - Ciência das Redes.pdf`
* **Feedback do Prof. Ricardo Lüders (03/11):**
  * Tema validado, com pedido adicional expresso para **analisar o tempo de queda**: diferenciar quais dependências fazem outras serem afetadas **na hora**, quais **não são afetadas instantaneamente**, e **quanto tempo** as dependências demoram para serem afetadas quando uma dependência-chave cai.
* **Prazos rígidos (referência: início em 27/11/2026):**
  * **01/12/2026:** Entrega dos slides por todos os grupos e início das apresentações (duração máxima: **8 minutos**).
    * *Formato definido pelo usuário:* estrutura de apresentação completa em **Markdown** (`projetoFinal/apresentacao/ESTRUTURA_SLIDES_FINAL.md`) + figuras em alta resolução (`projetoFinal/figuras/`), para montagem manual dos slides.
  * **08/12/2026:** Entrega do relatório escrito final.
    * *Formato definido pelo usuário:* projeto **LaTeX (`.tex`) pronto para compilação no Overleaf** (`projetoFinal/relatorio_latex/main.tex` + `referencias.bib` + figuras).
* **Requisitos mínimos obrigatórios do edital:**
  * Rede própria ou enriquecida com informações novas; tamanho $> 100$ nós (nosso escopo: 1.500 pacotes *seed* + fechamento transitivo, estimando ~2.000–3.500 nós).
  * Relatório escrito deve conter: breve introdução; descrição da rede com principais propriedades; metodologia e técnicas utilizadas; resultados seletivos e relevantes; breve conclusão.
  * Apresentação (8 min) deve seguir: Objetivo; Apresentação da rede; Abordagem(ns) utilizada(s); Resultados; Conclusão.

## 4. Ambiente Técnico Verificado

Qualquer agente executando scripts neste projeto **deve usar o ambiente virtual do workspace**:
* **Interpretador:** `/home/philzerantc/Documentos/cienciaDasRedes/.venv/bin/python` (relativo à raiz: `.venv/bin/python`)
* **Bibliotecas instaladas e verificadas:**
  * Grafos e visualização: `networkx==3.6.1` (inclui `louvain_communities`, `greedy_modularity_communities`, `k_core`, `pagerank`, `hits`, `betweenness_centrality`, `attribute_assortativity_coefficient`, `directed_configuration_model`), `fa2_modified==0.4` (ForceAtlas2), `matplotlib==3.11.2`, `pillow==12.3.0`
  * Dados e estatística: `pandas==3.0.5`, `numpy==2.5.3`, `scipy==1.18.1`
  * Coleta e parsing: `httpx==0.28.1`, `requests==2.34.2`, `packaging==26.3` (parser oficial PEP 508/PEP 440!), `tqdm==4.70.1`
* **ATENÇÃO — Bibliotecas NÃO instaladas no `.venv`:** `seaborn`, `igraph`, `leidenalg`, `python-louvain`, `powerlaw`, `scikit-learn`. **Não importar essas bibliotecas** — implementar gráficos diretamente com `matplotlib` estilizado profissionalmente, comunidades via `networkx.algorithms.community`, NMI/ARI e ajuste de lei de potência MLE (Clauset-Shalizi-Newman) diretamente com `numpy`/`scipy`.

## 5. Fontes de Dados e Contratos de API (100% Públicas e Gratuitas)

1. **Seeds e Volume de Downloads (BigQuery / Top PyPI Packages):**
   * Endpoint: `https://raw.githubusercontent.com/hugovk/top-pypi-packages/master/top-pypi-packages-30-days.min.json`
   * Retorna os 15.000 pacotes mais baixados nos últimos 30 dias (`rows[i]["project"]`, `rows[i]["download_count"]`).
2. **Metadados, Dependências PEP 508 e Histórico de Releases (PyPI JSON API):**
   * Endpoint: `https://pypi.org/pypi/{pkg}/json`
   * Campos críticos:
     * `info.requires_dist`: lista de strings PEP 508 com especificadores de versão e marcadores de ambiente;
     * `info.license` / `info.license_expression` / `info.classifiers`: licença e classificadores de domínio (`Topic :: ...`);
     * `releases`: dicionário `{versao: [{upload_time_iso_8601, yanked, ...}]}` usado para extrair idade, última atualização, contagem de versões e **cadência empírica de releases $\Delta t_{\text{rel}}(u)$**.
3. **Vulnerabilidades e Janelas Históricas (OSV.dev API):**
   * Batch endpoint: `POST https://api.osv.dev/v1/querybatch` com `{"queries": [{"package": {"name": pkg, "ecosystem": "PyPI"}}]}` (rápido para contagens);
   * Detalhe de vulnerabilidade / query completa: `POST https://api.osv.dev/v1/query` (retorna `id`, `published`, `modified`, `severity`, `affected[].ranges[].events` com `introduced` e `fixed`).

## 6. Modelagem Formal da Rede e do Tempo de Queda

### 6.1. Definição do Grafo
$$\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{X}_{\mathcal{V}}, \mathcal{W}_{\mathcal{E}})$$
* **Nós ($\mathcal{V}$):** Pacotes PyPI com identificador normalizado segundo **PEP 503** (`re.sub(r"[-_.]+", "-", name).lower()`). *Lição do protótipo de 02/11:* sem PEP 503, `typing-extensions` e `typing_extensions` viram nós duplicados.
* **Direção das arestas ($\mathcal{E}$):**
  * No grafo de dependências $G$, $(u, v) \in \mathcal{E}$ significa **$u$ depende de $v$** ($u \to v$).
  * No grafo reverso de impacto $G^T$, $(v, u) \in \mathcal{E}^T$ representa a **direção de propagação da falha** ($v \leadsto u$: se $v$ falha, $u$ é afetado).
  * Consequência importante para *PageRank*: no grafo $G$ ($u \to v$), o PageRank flui naturalmente para os nós mais dependidos (infraestrutura base).
* **Subgrafos padronizados:**
  * $G_{\text{mand}}$: apenas arestas obrigatórias de runtime (`is_mandatory == True`, excluindo `; extra == ...`); grafo principal para topologia, centralidades e cascatas obrigatórias.
  * $G_{\text{full}}$: todas as arestas coletadas, incluindo dependências opcionais (`extra`), usado na análise comparativa de impacto condicional/temporal.

### 6.2. Regimes de Acoplamento Temporal das Arestas (PEP 508)
Cada aresta $(u \to v)$ é parseada via `packaging.requirements.Requirement` e classificada em:
1. **`unpinned` (Aberta — queda instantânea $t = 0$):** obrigatória e sem limite superior de versão (ex.: `certifi>=2023.5.7`, `numpy`). Qualquer nova versão quebrada/comprometida de $v$ atinge novas instalações de $u$ imediatamente.
2. **`capped` (Faixa com teto — amortecedor parcial):** obrigatória com limite superior (ex.: `urllib3<3,>=1.26`). Queda instantânea ($t = 0$) para falhas *minor/patch*; retida até nova release de $u$ para quebras *major*.
3. **`pinned` (Cravada — fusível temporal $t > 0$):** obrigatória com igualdade exata (`==`) ou faixa muito estrita (`~=X.Y.Z` no nível de patch). Protege $u$ contra novas releases quebradas de $v$ até que o mantenedor de $u$ publique atualização movendo o *pin* (com o paradoxo inverso: atrasa igualmente a adoção de correções de CVEs).
4. **`extra` (Opcional / condicional):** declarada com marcador `extra == "..."`. Não afeta o uso padrão de $u$; impacto restrito a ambientes que solicitam o extra.

### 6.3. Modelo Temporal de Propagação de Queda
No grafo reverso $G^T$, cada aresta $(v \to u)$ recebe latência $\tau_{vu}$ (em dias), calibrada pela **cadência empírica de releases** $\Delta t_{\text{rel}}(u)$ extraída do histórico real do PyPI:
* **Cenário 1 — Quebra *Minor/Patch* ou Supply-Chain na versão mais nova:**
  * `unpinned` e `capped`: $\tau_{vu} = 0$ dias (**queda instantânea**);
  * `pinned`: $\tau_{vu} = \Delta t_{\text{rel}}(u)$ (determinístico) ou exponencial com taxa $\lambda_u = 1/\Delta t_{\text{rel}}(u)$ (estocástico).
* **Cenário 2 — Quebra *Major* (incompatibilidade de API):**
  * `unpinned`: $\tau_{vu} = 0$ dias (**queda instantânea**);
  * `capped` e `pinned`: $\tau_{vu} = \Delta t_{\text{rel}}(u)$ (ou $\frac{1}{2}\Delta t_{\text{rel}}(u)$ sob renovação de Poisson para tempo esperado até a próxima release).
* **Métricas temporais:**
  * **Tempo de Chegada (Dijkstra temporal em $G^T$):** $T(u \mid v_0) = \min_{P: v_0 \leadsto u} \sum_{(x,y)\in P} \tau_{xy}$.
  * **Subgrafo de Queda Instantânea ($T = 0$):** conjunto $\{u : T(u \mid v_0) = 0\}$ — dependentes atingidos na hora.
  * **Curva Temporal de Contágio $F(t)$:** fração de nós atingidos em $t \in \{0, 7, 30, 90, 180, 365\}$ dias, além de $T_{50}$ e $T_{90}$.
  * **Simulação Estocástica SI Heterogênea (Monte Carlo):** faixas de confiança temporais comparando hubs-chave.
  * **Validação Histórica Real (OSV.dev + PyPI):** janela empírica (em dias) entre introdução, publicação e correção de CVEs reais em pacotes centrais.

## 7. Contrato de Dados entre Fases

Todos os scripts em `projetoFinal/src/` consomem os arquivos padronizados produzidos na Fase 1:
* `projetoFinal/dados/rede_pypi.graphml` — grafo direcionado completo com atributos de nó e aresta.
* `projetoFinal/dados/nos.csv` — colunas:
  `node_id`, `is_seed`, `downloads_30d`, `license_raw`, `license_group`, `domain`, `first_release_date`, `last_release_date`, `age_days`, `days_since_last_release`, `total_releases`, `releases_last_2y`, `median_release_interval_days`, `mean_release_interval_days`, `cve_count`, `cve_high_critical_count`, `has_cve`.
* `projetoFinal/dados/arestas.csv` — colunas:
  `source`, `target`, `coupling_regime`, `is_mandatory`, `has_env_marker`, `specifier`, `raw_req`.
* `projetoFinal/dados/osv_vulns.csv` — colunas:
  `node_id`, `vuln_id`, `published_date`, `modified_date`, `introduced_version`, `fixed_version`, `introduced_date`, `fixed_date`, `exposure_days`, `severity_label`, `cvss_score`.

## 8. Decisões Arquiteturais Já Validadas pelo Usuário

| Data | Decisão | Justificativa |
| :--- | :--- | :--- |
| 2026-11-02 | Tema: Rede direcionada de dependências do PyPI | Viabilidade 100% aberta, relevância em cibersegurança, alta sofisticação em Redes Complexas. |
| 2026-11-03 | Incluir análise de **tempo de queda** | Pedido explícito do Prof. Ricardo Lüders na validação do tema. |
| 2026-11-27 | Escopo: **1.500–2.000 seeds + fechamento transitivo** | Garante cobertura robusta do núcleo do PyPI sem truncamento de fronteira. |
| 2026-11-27 | Relatório final em **LaTeX (`.tex`)** para Overleaf | Preferência do usuário para entrega de 08/12. |
| 2026-11-27 | Slides finais como **estrutura em Markdown + figuras** | Usuário fará a diagramação visual dos slides manualmente para 01/12. |
| 2026-11-27 | Documentação em `projetoFinal/.planning/` | Garante rastreabilidade e continuidade total em novas sessões/chats. |
