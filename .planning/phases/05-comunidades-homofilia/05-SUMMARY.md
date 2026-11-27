# Phase 05 Summary: Eixo 3 — Comunidades, Alinhamento Funcional, Homofilia e ForceAtlas2

**Status:** Concluída e verificada
**Data de execução:** 2026-11-27 (tempo total: 21,80 s)
**Script criado:** `projetoFinal/src/05_comunidades_homofilia.py`
**Requisitos atendidos:** `COMM-01`, `COMM-02`, `COMM-03`

---

## 1. Artefatos Produzidos

| Arquivo | Descrição |
| :--- | :--- |
| `projetoFinal/src/05_comunidades_homofilia.py` | Louvain/Greedy/LPA + modelo nulo, NMI/ARI, cartografia Guimerà–Amaral, homofilia (200 permutações) e ForceAtlas2 |
| `projetoFinal/tabelas/comunidades_algoritmos.csv` | Comparação de Modularidade $Q$, modelo nulo ($z$-score), NMI e ARI entre algoritmos |
| `projetoFinal/tabelas/comunidades_resumo.csv` | Perfil das 21 comunidades Louvain (tamanho, domínio predominante, pureza, taxa de CVEs, regimes PEP 508, top-5 hubs) |
| `projetoFinal/tabelas/nos_comunidades_cartografia.csv` | Atribuição de comunidade, $z_i$, $P_i$ e papel cartográfico Guimerà–Amaral para os 1.374 nós do LWCC |
| `projetoFinal/tabelas/homofilia_assortatividade.csv` | Assortatividade de grau (5 variantes) e homofilia de domínio, licença e CVEs com $p$-valor empírico |
| `projetoFinal/tabelas/matriz_mistura_licencas.csv` | Matriz de mistura direcionada de licenças (`permissive` / `copyleft` / `other_unknown`) |
| `projetoFinal/figuras/fig09_composicao_comunidades.png` (`.pdf`) | Composição funcional das Top-8 comunidades + cartografia Guimerà–Amaral ($P_i \times z_i$) |
| `projetoFinal/figuras/fig10_rede_forceatlas2_comunidades.png` (`.pdf`) | Mapa ForceAtlas2 do núcleo ($k \ge 4$, 492 nós) colorido por comunidades Louvain |
| `projetoFinal/figuras/fig11_rede_forceatlas2_risco.png` (`.pdf`) | Mesmo layout ForceAtlas2 colorido por risco sistêmico e presença de CVEs |

---

## 2. Principais Resultados Obtidos

### 2.1. Modularidade e Comunidades Reais do PyPI (`COMM-01`, `COMM-02`)
* **Louvain (`resolution = 1.0`) no LWCC ($1.374$ nós, $3.919$ arestas):**
  * **21 comunidades**, Modularidade **$Q = 0{,}5742$** vs. Configuration Model nulo ($0{,}3885 \pm 0{,}0018$, **$z = +105{,}6$**), superando Greedy Modularity ($Q = 0{,}5323$, 25 comunidades) e Label Propagation ($Q = 0{,}3435$, 104 comunidades).
  * **Alinhamento funcional com domínios oficiais do PyPI:** **NMI $= 0{,}1667$** vs. nulo $0{,}0186$ (**$z = +54{,}5, p = 0{,}0050$**, 9× acima do acaso); ARI $= 0{,}0680$.
* **Sub-ecossistemas temáticos emergentes e sua governança temporal:**
  * **C3 (`packaging / pyyaml / numpy / fsspec`, $n=152$):** *Ciência de Dados & IA* (**65,6% pureza**), **27,0% CVEs**, 74,5% arestas `unpinned`.
  * **C4 (`idna / requests / pydantic-core / annotated-types`, $n=149$):** *APIs & Validação HTTP* — maior incidência de vulnerabilidades (**28,2% com CVEs**).
  * **C6 (`opentelemetry-api / otel-sdk / wrapt`, $n=80$):** *Observabilidade / OpenTelemetry* (**70,1% pureza Cloud/DevOps**), só **8,8% CVEs** e apenas **23,0% `unpinned`** (77% `capped/pinned`!).
  * **C7 (`protobuf / google-auth / grpcio`, $n=77$):** *Google Cloud & gRPC* (**73,5% pureza Cloud/DevOps**), só **9,1% CVEs** e apenas **19,6% `unpinned`** (80,4% `capped/pinned`!).
  * **C8 (`tomli / platformdirs / pathspec / filelock`, $n=68$):** *DevTools & Build* (**52,7% pureza Dev & Testes**).
  * **C9 (`wcwidth / traitlets / tornado / jupyter-core`, $n=60$):** *Ecossistema Jupyter* (**86,7% `unpinned`**!).

> **Conexão Eixo 2B $\times$ Eixo 3:** Comunidades corporativas/cloud (C7 Google/gRPC e C6 OpenTelemetry) exibem governança de versões muito mais restritiva (~20%–23% `unpinned`), enquanto ecossistemas de notebooks, templates e utilitários (C9 Jupyter, C2 Jinja2/Pygments) mantêm ~85%–87% de dependências abertas (`unpinned`).

### 2.2. Cartografia de Guimerà & Amaral ($P_i \times z_i$)
* **Hubs Globais / Kinless ($R7$, $z_i \ge 2{,}5, P_i \ge 0{,}75$):** `typing-extensions` ($z_i=11{,}80, P_i=0{,}827$), `packaging` ($z_i=5{,}92, P_i=0{,}794$) e `python-dateutil` ($z_i=5{,}33, P_i=0{,}773$) — infraestrutura transversal que conecta quase todas as comunidades.
* **Hubs Provinciais ($R5$, $z_i \ge 2{,}5, P_i < 0{,}30$):** `numpy` ($z_i=8{,}84, P_i=0{,}282$) e `pytest` ($z_i=5{,}46, P_i=0{,}237$) — grandes pilares *dentro* de seus respectivos domínios (Ciência de Dados e Testes), com baixa dispersão inter-comunidades.
* **Hubs Conectores ($R6$, $0{,}30 \le P_i < 0{,}75$):** `pydantic` ($P_i=0{,}687$), `urllib3` ($P_i=0{,}660$), `aiohttp` ($P_i=0{,}722$), `apache-airflow-core` ($P_i=0{,}671$), `opentelemetry-api` ($P_i=0{,}479$).

### 2.3. Homofilia e Assortatividade (`COMM-03` — 200 Permutações)
* **Homofilia de Domínio (`Topic PyPI`):** **$r = +0{,}2916$** vs. nulo $-0{,}0011$ (**$z = +29{,}89, p = 0{,}0050$**) — forte agrupamento funcional.
* **Homofilia de Licença (`permissive` vs. `copyleft`):** **$r = +0{,}1114$** vs. nulo $-0{,}0004$ (**$z = +7{,}54, p = 0{,}0050$**). Na matriz de mistura direcionada:
  * Pacotes **permissivos** dependem de outros permissivos em **96,82%** das arestas e de `copyleft` em apenas **2,18%** (81 arestas);
  * Pacotes **`copyleft`** dependem de outros `copyleft` em **11,33%** das arestas (**5,2× maior**), evidenciando a **barreira legal de contágio de licença (GPL/AGPL)** impressa na topologia do PyPI!
* **Homofilia de Vulnerabilidade (`has_cve`):** **$r = +0{,}0197$** ($z = +1{,}32, p = 0{,}1642$ — **não significativa**). Pacotes com CVEs **não formam um gueto isolado**: estão dispersos por todo o núcleo (confirmado visualmente em `fig11_rede_forceatlas2_risco`), explicando como 17,3% de pacotes vulneráveis conseguem expor **51,8%** de toda a rede!
