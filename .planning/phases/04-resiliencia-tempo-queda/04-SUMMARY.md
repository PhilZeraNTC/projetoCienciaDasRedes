# Phase 04 Summary: Eixo 2 — Resiliência, Cascatas e Dinâmica Temporal de Queda

**Status:** Concluída e verificada (Planos `04-01` e `04-02`)
**Data de execução:** 2026-11-27 (`04a`: 3,88 s; `04b`: 6,48 s)
**Scripts criados:** `projetoFinal/src/04a_percolacao_cascatas.py` e `projetoFinal/src/04b_dinamica_temporal_queda.py`
**Requisitos atendidos:** `RES-01`, `RES-02`, `RES-03`, `TEMP-01`, `TEMP-02`, `TEMP-03`, `TEMP-04`

---

## 1. Artefatos Produzidos

| Arquivo | Descrição |
| :--- | :--- |
| `projetoFinal/src/04a_percolacao_cascatas.py` | Percolação exata (Union-Find reverso + 30 MC), *Cascade Blast Radius* (incl. Greedy Max-Cover) e exposição real a CVEs |
| `projetoFinal/src/04b_dinamica_temporal_queda.py` | Regimes PEP 508, subgrafo $T=0$, Dijkstra temporal em $G^T$, modelo SI estocástico (100 MC/hub) e validação histórica OSV.dev |
| `projetoFinal/tabelas/percolacao_resumo.csv` | Índice $R$ de Schneider, $S(1\%, 5\%, 10\%)$ e pontos de colapso $f_{50}, f_{10}$ para 5 estratégias |
| `projetoFinal/tabelas/blast_radius_top20.csv` | Top-20 impacto de nó único (direto $h=1$ vs. indireto $h \ge 2$ e profundidade máxima) |
| `projetoFinal/tabelas/cascata_acumulada.csv` | Fração derrubada para $k \in \{1, 5, 10, 16, 32, 80, 160\}$ nós (6 estratégias) |
| `projetoFinal/tabelas/exposicao_real_cves.csv` | Exposição direta ($h=0, 1$) e transitiva ($h \ge 2$) a CVEs existentes em $G_{\text{mand}}$ e $G_{\text{full}}$ |
| `projetoFinal/tabelas/regimes_por_dominio_e_kcore.csv` | Distribuição de arestas `unpinned`/`capped`/`pinned` por domínio |
| `projetoFinal/tabelas/impacto_instantaneo_vs_retardado.csv` | Decomposição $T=0$ vs. $T>0$ (Major e Minor/Patch), $T_{50}$, $T_{90}$ e camada `extra` nos Top-25 hubs |
| `projetoFinal/tabelas/tempo_chegada_hubs.csv` | Curva $F(t)$ nos marcos $t \in \{0, 7, 30, 90, 180, 365\}$ dias por hub |
| `projetoFinal/tabelas/tempo_por_salto_hops.csv` | Amortecimento temporal (mediana, média, P90 e % $T=0$) por camada de saltos ($h = 1 \dots 6$) |
| `projetoFinal/tabelas/validacao_historica_osv.csv` + `paradoxo_pinning_hubs_cve.csv` | Janelas reais de exposição no OSV.dev por severidade e trade-off proteção vs. atraso de remediação |
| `projetoFinal/figuras/fig04` a `fig08` (PNG 300 DPI + PDF vetorial) | 5 figuras duplas de alta resolução, todas inspecionadas visualmente |

---

## 2. Principais Resultados — Eixo 2A: Percolação, Cascatas e Exposição Real (`RES-01..03`)

### 2.1. Robustez Topológica (Percolação — Índice $R$ de Schneider)
* **Falhas Aleatórias (30 MC):** **$R = 0{,}3488 \pm 0{,}0081$** — exige remover **74,8%** da rede para reduzir o LWCC abaixo de 10% (alta robustez a abandono comum).
* **Ataque por In-Degree:** **$R = 0{,}0864$** (**4,0× mais frágil** que falhas aleatórias!) — remover apenas **16,0%** dos pacotes colapsa o ecossistema inteiro ($f_{50} = 10{,}1\%$).
* **Ataque por PageRank:** $R = 0{,}1300$ ($f_{10} = 29{,}8\%$) · **CVEs (OSV.dev):** $R = 0{,}1536$ ($f_{10} = 28{,}5\%$, **2,3× mais destrutivo** que falhas aleatórias!) · **Betweenness:** $R = 0{,}1620$ ($f_{10} = 28{,}6\%$).

### 2.2. Cascata Transitiva (*Blast Radius* em $G^T_{\text{mand}}$)
* **1 único pacote** (`typing-extensions`, 0,06% da rede) derruba **37,78%** de todo o ecossistema.
* **10 pacotes (0,63% da rede)** no ataque **Greedy Max-Cover** (`typing-extensions`, `tzdata`, `numpy`, `packaging`, `certifi`, `pycparser`, `click`, `six`, `protobuf`, `pyyaml`) derrubam **51,38%** (mais da metade do PyPI!), contra apenas **4,73%** em falhas aleatórias (**10,9× mais destrutivo**).
* **1% da rede (16 nós)** derruba **54,14%**; **5% (80 nós)** derruba **65,73%**; **10% (160 nós)** derruba **72,49%**.

### 2.3. Exposição Real a CVEs Existentes (OSV.dev)
* Embora apenas **17,29% (276 pacotes)** possuam CVEs próprias ($h=0$), a rede de dependências obrigatórias ($G_{\text{mand}}$) amplia a exposição para **51,82% (827 pacotes)** — sendo **30,76%** por dependência direta ($h=1$) e **3,76%** por exposição transitiva oculta ($h \ge 2$).
* Considerando apenas vulnerabilidades **HIGH/CRITICAL**, **47,18% (753 pacotes)** do ecossistema está exposto em $G_{\text{mand}}$ (e **66,79% / 1.066 pacotes** em $G_{\text{full}}$ com extras; **68,36%** para todas as CVEs em $G_{\text{full}}$).

---

## 3. Principais Resultados — Eixo 2B: Dinâmica Temporal de Queda (`TEMP-01..04`, Feedback do Prof. Ricardo Lüders)

### 3.1. Quais Dependências Caem na Hora ($T = 0$) vs. Não Caem Instantaneamente ($T > 0$)?
* **Cultura de Acoplamento por Domínio (`fig06a`):**
  * **Web & HTTP** é o domínio mais exposto a quedas imediatas: **80%** das arestas obrigatórias são `unpinned` (só 17% `capped`, 3% `pinned`).
  * **Cloud & DevOps** é o domínio mais defensivo: apenas **44%** `unpinned`, **45%** `capped` e **11%** `pinned` (mais que o dobro da taxa global de *pinning*!).
* **Quebras Minor/Patch vs. Major nos Top Hubs (`fig06b`):**
  * Em falhas **Minor/Patch** (ex.: regressão ou comprometimento *supply-chain* numa nova release `x.y.(z+1)`), entre **85% e 97%** dos dependentes dos top hubs caem **NA HORA ($T = 0$)**.
  * **Exceção emblemática — `pydantic-core` (129 dependentes):** apenas **5,43%** caem em $T = 0$ em Minor/Patch (e **3,10%** em Major), porque `pydantic` **crava exatamente (`==`)** a versão de `pydantic-core`, funcionando como um **fusível perfeito** para os outros 128 dependentes!
  * Em quebras **Major** (incompatibilidade de API), o contraste é dramático:
    * **Queda majoritariamente instantânea:** `numpy` (**83%** em $T=0$), `packaging` (**68,5%**, $T_{50}=0$d), `typing-extensions` (**67,1%**, $T_{50}=0$d) e `tzdata` (**63,5%**).
    * **Forte blindagem inicial por `capped` em intermediários:** **`charset-normalizer`** (apenas **2,17%** em $T=0$!) e **`urllib3`** (apenas **7,95%** em $T=0$!) têm ~92%–98% de seus dependentes protegidos inicialmente porque `requests` declara tetos superiores (`urllib3<3`, `charset_normalizer<4`), dilatando $T_{90}$ para **28–29 dias** (Dijkstra) e ~**55 dias** na média estocástica SI! Da mesma forma, `idna` cai só **21,3%** em $T=0$ e `opentelemetry-api` só **15,1%**.
  * **Camada condicional (`extra`):** Cada hub de infraestrutura ainda possui de **+422 a +830 dependentes adicionais** alcançáveis apenas quando extras opcionais são instalados — que **não são afetados** no uso padrão.

### 3.2. Quanto Tempo Demora e Amortecimento em Profundidade (`fig07`)
* **Efeito Filtro Passa-Baixa por Saltos (`tempo_por_salto_hops.csv`):**
  * **$h = 1$ (diretos, $n=1.127$):** **71,1%** caem na hora em Major (**99,0%** em Minor/Patch), mediana = **0 dias**, média = **3,1 dias**, P90 = **10,8 dias**.
  * **$h = 2$ ($n=2.046$):** apenas **41,4%** caem na hora em Major, mediana = **2,8 dias**, média = **6,7 dias**, P90 = **17,6 dias**.
  * **$h = 3$ ($n=1.066$):** apenas **23,1%** caem na hora em Major, mediana = **4,0 dias**, média = **11,2 dias**, P90 = **28,3 dias**.
  * **$h = 4$ ($n=341$):** apenas **16,1%** caem na hora em Major.
  * Esse decaimento acompanha de perto o modelo analítico $p_{\text{unp}}^h \approx 0{,}633^h$ ($63\% \to 40\% \to 25\% \to 16\%$), demonstrando que camadas intermediárias amortecem exponencialmente a propagação instantânea!

### 3.3. Validação Histórica Real (OSV.dev) e o Paradoxo do Pinning (`fig08`)
* **Janelas reais de exposição (OSV.dev, `introduced != "0"`, $n = 563$):** mediana global de **491,0 dias** (~16 meses), sendo **464 dias** para CVEs **CRITICAL** ($n=51$) e **639,5 dias** para **HIGH** ($n=250$). Em 90,0% dos casos o patch é publicado antes da divulgação pública (`disclosure_to_fix` mediana = **-8,0 dias**).
* **Caso emblemático do Paradoxo do Pinning — `pyasn1`:** possui **9 CVEs (todas High/Critical)** e **84 dependentes**; 92,9% deles ficam blindados em $t = 0$ por restrições *capped/pinned*, **mas exatamente essas barreiras impõem um atraso mediano de 102,2 dias (> 3 meses)** para a absorção de atualizações/correções em toda a cadeia! O mesmo trade-off aparece em `tornado` (27 CVEs, atraso 34,6d), `grpcio` (6 CVEs, 90,1% protegidos, atraso 16,3d), `protobuf` (5 CVEs, 87,5% protegidos, 12,4d) e `cryptography` (24 CVEs, 60,4% protegidos, 11,6d).
