#!/usr/bin/env python3
"""
Fase 4B (Plano 04-02) — Dinâmica Temporal de Queda (Feedback do Prof. Ricardo Lüders).

Responde empiricamente:
  1. Quais dependências fazem outras caírem NA HORA (T = 0) vs. NÃO caírem instantaneamente (T > 0)?
  2. Quanto tempo (em dias) as dependências demoram para serem afetadas quando um pacote-chave cai?
  3. Validação histórica real (OSV.dev + PyPI) e o Paradoxo do Pinning.

Requisitos cobertos: TEMP-01, TEMP-02, TEMP-03, TEMP-04
Entradas:
  - projetoFinal/dados/rede_pypi.graphml
  - projetoFinal/dados/nos.csv
  - projetoFinal/dados/arestas.csv
  - projetoFinal/dados/osv_vulns.csv
  - projetoFinal/tabelas/nos_centralidades.csv
Saídas:
  - projetoFinal/tabelas/regimes_por_dominio_e_kcore.csv
  - projetoFinal/tabelas/impacto_instantaneo_vs_retardado.csv
  - projetoFinal/tabelas/tempo_chegada_hubs.csv
  - projetoFinal/tabelas/tempo_por_salto_hops.csv
  - projetoFinal/tabelas/validacao_historica_osv.csv
  - projetoFinal/figuras/fig06_instantaneo_vs_retardado.png (.pdf)
  - projetoFinal/figuras/fig07_curvas_temporais_queda.png (.pdf)
  - projetoFinal/figuras/fig08_validacao_osv_paradoxo_pinning.png (.pdf)
"""

from __future__ import annotations

import heapq
import time
from typing import Any

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from estilo_figuras import (
    DOMAIN_LABELS_PT,
    PALETTE,
    REGIME_COLORS,
    ROOT_DIR,
    TAB_DIR,
    aplicar_estilo_cientifico,
    salvar_figura,
)

DATA_DIR = ROOT_DIR / "dados"
MC_TEMP_RUNS = 100
RNG_SEED = 42


# ---------------------------------------------------------------------------
# Dijkstra Temporal em G^T (grafo reverso de impacto: v -> u)
# ---------------------------------------------------------------------------
def build_reverse_impact_graph(
    G_mand: nx.DiGraph,
    cadence_map: dict[str, float],
    scenario: str = "major",
    wait_factor: float = 0.5,
) -> nx.DiGraph:
    """
    Constrói G^T ponderado no tempo (peso = atraso em dias na aresta v -> u):
      - scenario='minor_patch': unpinned e capped => tau = 0; pinned => wait_factor * cadence(u)
      - scenario='major':       unpinned => tau = 0; capped e pinned => wait_factor * cadence(u)
    """
    G_imp = nx.DiGraph()
    G_imp.add_nodes_from(G_mand.nodes())
    for u, v, d in G_mand.edges(data=True):
        # u depende de v => impacto flui v -> u
        reg = d.get("coupling_regime", "unpinned")
        if scenario == "minor_patch":
            is_instant = reg in ("unpinned", "capped")
        else:  # major
            is_instant = reg == "unpinned"
        tau = 0.0 if is_instant else max(0.5, wait_factor * cadence_map.get(u, 30.89))
        G_imp.add_edge(v, u, weight=tau, is_instant=is_instant, regime=reg)
    return G_imp


def temporal_dijkstra(G_imp: nx.DiGraph, source: str) -> dict[str, float]:
    """Retorna tempo mínimo de chegada T(u | source) em dias para todos os dependentes alcançáveis."""
    dist: dict[str, float] = {source: 0.0}
    heap: list[tuple[float, str]] = [(0.0, source)]
    while heap:
        d_cur, x = heapq.heappop(heap)
        if d_cur > dist[x]:
            continue
        for y, edata in G_imp[x].items():
            nd = d_cur + edata["weight"]
            if nd < dist.get(y, float("inf")):
                dist[y] = nd
                heapq.heappush(heap, (nd, y))
    del dist[source]  # retorna apenas os dependentes (exclui o próprio hub falho)
    return dist


def stochastic_si_monte_carlo(
    G_mand: nx.DiGraph,
    cadence_map: dict[str, float],
    source: str,
    scenario: str,
    t_grid: np.ndarray,
    n_runs: int = MC_TEMP_RUNS,
    seed: int = RNG_SEED,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Simulação estocástica SI heterogênea (processo de renovação de Poisson):
      - Arestas abertas (is_instant): atraso determinístico 0 dias;
      - Arestas com barreira (pinned/capped): atraso ~ Exp(scale = cadence(u)),
        pois taxa de atualização do pacote u é lambda_u = 1 / cadence(u).
    Retorna média, p05, p50, p95 da fração dos dependentes alcançáveis atingidos até t.
    """
    # Extrai apenas o subgrafo induzido pelos dependentes alcançáveis de source (super rápido!)
    G_rev = G_mand.reverse(copy=False)
    reach = list(nx.descendants(G_rev, source))
    total_reach = len(reach)
    if total_reach == 0:
        z = np.zeros_like(t_grid, dtype=float)
        return z, z, z, z

    sub_nodes = set(reach) | {source}
    adj_local: dict[str, list[tuple[str, bool, float]]] = {u: [] for u in sub_nodes}
    for u, v, d in G_mand.edges(data=True):
        if v in sub_nodes and u in sub_nodes:
            reg = d.get("coupling_regime", "unpinned")
            is_inst = (reg in ("unpinned", "capped")) if scenario == "minor_patch" else (reg == "unpinned")
            adj_local[v].append((u, is_inst, max(0.5, cadence_map.get(u, 30.89))))

    rng = np.random.default_rng(seed)
    curves = np.zeros((n_runs, len(t_grid)), dtype=float)

    for r in range(n_runs):
        # Dijkstra com tempos exponenciais realizados (matematicamente equivalente a Gillespie SI)
        dist: dict[str, float] = {source: 0.0}
        heap: list[tuple[float, str]] = [(0.0, source)]
        while heap:
            d_cur, x = heapq.heappop(heap)
            if d_cur > dist[x]:
                continue
            for y, is_inst, scale in adj_local[x]:
                w = 0.0 if is_inst else float(rng.exponential(scale=scale))
                nd = d_cur + w
                if nd < dist.get(y, float("inf")):
                    dist[y] = nd
                    heapq.heappush(heap, (nd, y))
        arr_times = np.array([t for node, t in dist.items() if node != source], dtype=float)
        arr_times.sort()
        # Número de nós atingidos até cada t na grade
        counts = np.searchsorted(arr_times, t_grid, side="right")
        curves[r] = counts / total_reach

    return (
        curves.mean(axis=0),
        np.percentile(curves, 5, axis=0),
        np.percentile(curves, 50, axis=0),
        np.percentile(curves, 95, axis=0),
    )


# ---------------------------------------------------------------------------
# Visualizações (fig06, fig07, fig08)
# ---------------------------------------------------------------------------
def plot_instantaneo_vs_retardado(
    df_edges: pd.DataFrame, df_cent: pd.DataFrame, df_imp: pd.DataFrame
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.8, 6.2), gridspec_kw={"width_ratios": [1.0, 1.58]}
    )

    # (a) Distribuição de Regimes PEP 508 por Domínio do Pacote Dependente (em G_mand)
    df_em = df_edges[df_edges["is_mandatory"]].merge(
        df_cent[["node_id", "domain"]], left_on="source", right_on="node_id", how="left"
    )
    dom_order = ["system_utils", "data_science_ai", "cloud_devops", "dev_testing", "web_http", "other_unknown"]
    ct = pd.crosstab(df_em["domain"], df_em["coupling_regime"], normalize="index").reindex(dom_order).fillna(0.0) * 100.0
    for col in ("unpinned", "capped", "pinned"):
        if col not in ct.columns:
            ct[col] = 0.0

    y = np.arange(len(dom_order))
    u_v = ct["unpinned"].to_numpy()
    c_v = ct["capped"].to_numpy()
    p_v = ct["pinned"].to_numpy()

    ax1.barh(y, u_v, color=REGIME_COLORS["unpinned"], alpha=0.88, label="Unpinned ($T=0$ sempre)")
    ax1.barh(y, c_v, left=u_v, color=REGIME_COLORS["capped"], alpha=0.88, label="Capped ($T=0$ minor; retém major)")
    ax1.barh(y, p_v, left=u_v + c_v, color=REGIME_COLORS["pinned"], alpha=0.92, label="Pinned ($T>0$ fusível temporal)")

    for i in range(len(dom_order)):
        ax1.text(u_v[i] / 2, i, f"{u_v[i]:.0f}%", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
        if c_v[i] >= 12:
            ax1.text(u_v[i] + c_v[i] / 2, i, f"{c_v[i]:.0f}%", ha="center", va="center", color="white", fontsize=8.3, fontweight="bold")
        if p_v[i] >= 8:
            ax1.text(u_v[i] + c_v[i] + p_v[i] / 2, i, f"{p_v[i]:.0f}%", ha="center", va="center", color="white", fontsize=8.1, fontweight="bold")

    ax1.set_yticks(y)
    ax1.set_yticklabels([DOMAIN_LABELS_PT[d] for d in dom_order])
    ax1.set_xlabel("Proporção das arestas obrigatórias (%)")
    ax1.set_title("(a) Regimes de Acoplamento PEP 508 por Domínio")
    ax1.set_xlim(0, 100)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=8.3)

    # (b) Top 12 Hubs: Queda Instantânea (Major) vs Retida por Cap vs Retida por Pin
    top12 = df_imp.head(12).iloc[::-1]
    y2 = np.arange(len(top12))
    inst_maj = top12["instant_major"].to_numpy()
    cap_shield = (top12["instant_minor_patch"] - top12["instant_major"]).to_numpy()
    pin_shield = top12["delayed_minor_patch"].to_numpy()

    ax2.barh(y2, inst_maj, color=REGIME_COLORS["unpinned"], alpha=0.88, label="Cai na hora mesmo em quebra Major ($T=0$)")
    ax2.barh(y2, cap_shield, left=inst_maj, color=REGIME_COLORS["capped"], alpha=0.88, label="Cai em Minor/Patch; retida em Major (Capped)")
    ax2.barh(y2, pin_shield, left=inst_maj + cap_shield, color=REGIME_COLORS["pinned"], alpha=0.92, label="Retida em ambos os cenários (Pinned, $T>0$)")

    for i, (tot, im, ext) in enumerate(
        zip(top12["total_mand_dependents"], top12["pct_instant_major"], top12["extra_only_dependents"])
    ):
        ax2.text(tot + 6, i, f"{int(tot)} ({im:.0f}% $T=0$) | +{int(ext)} extra", va="center", fontsize=8.0, color="#1E293B")

    ax2.set_yticks(y2)
    ax2.set_yticklabels(top12["node_id"])
    ax2.set_xlabel("Dependentes em $G_{\\mathrm{mand}}$ (e camada condicional extra)")
    ax2.set_title("(b) Decomposição Temporal do Blast Radius nos Top 12 Hubs")
    ax2.set_xlim(0, top12["total_mand_dependents"].max() * 1.44)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=8.3)

    fig.suptitle(
        "Eixo 2B — Quais Dependências Caem na Hora ($T=0$) vs. Ficam Protegidas Temporariamente ($T>0$)",
        fontsize=13.0,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.25)
    png_p, pdf_p = salvar_figura(fig, "fig06_instantaneo_vs_retardado")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


def plot_curvas_temporais(
    t_grid: np.ndarray,
    hub_curves_major: dict[str, dict[str, np.ndarray]],
    df_hops: pd.DataFrame,
    selected_hubs: list[str],
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.6, 5.5), gridspec_kw={"width_ratios": [1.42, 1.0]}
    )

    hub_colors = [
        PALETTE["navy"],
        PALETTE["red"],
        PALETTE["purple"],
        PALETTE["teal"],
        PALETTE["blue"],
        PALETTE["orange"],
    ]

    zoom = t_grid <= 120.0
    for idx, hub in enumerate(selected_hubs):
        c = hub_colors[idx % len(hub_colors)]
        res = hub_curves_major[hub]
        mean_c = res["mean"][zoom] * 100
        p05 = res["p05"][zoom] * 100
        p95 = res["p95"][zoom] * 100
        f0 = mean_c[0]
        ax1.plot(t_grid[zoom], mean_c, color=c, linewidth=2.3, label=f"{hub} ($t=0$: {f0:.0f}%)")
        ax1.fill_between(t_grid[zoom], p05, p95, color=c, alpha=0.11)

    ax1.axhline(50.0, color=PALETTE["slate"], linestyle=":", linewidth=1.0, alpha=0.65)
    ax1.axhline(90.0, color=PALETTE["slate"], linestyle="--", linewidth=0.9, alpha=0.55)
    ax1.text(98, 51.5, "$T_{50}$ (50%)", fontsize=8.3, color=PALETTE["slate"])
    ax1.text(98, 91.5, "$T_{90}$ (90%)", fontsize=8.3, color=PALETTE["slate"])

    ax1.set_xlabel("Tempo após a quebra Major do pacote-chave (dias)")
    ax1.set_ylabel("Fração dos dependentes alcançáveis afetados $F(t)$ (%)")
    ax1.set_title("(a) Propagação Temporal Estocástica SI (0–120 dias, IC 90%)")
    ax1.set_xlim(0, 120)
    ax1.set_ylim(0, 104)
    ax1.legend(loc="lower right", fontsize=8.4)

    # (b) Tempo mediano, médio e P90 de chegada por distância em saltos (h = 1..5)
    sub_h = df_hops[df_hops["hop"] <= 5]
    x = sub_h["hop"].to_numpy()
    w = 0.27
    ax2.bar(
        x - w,
        sub_h["major_mediana_dias_dijkstra"],
        width=w,
        color=PALETTE["blue"],
        alpha=0.90,
        label="Mediana (dias)",
    )
    ax2.bar(
        x,
        sub_h["major_media_dias_dijkstra"],
        width=w,
        color=PALETTE["amber"],
        alpha=0.90,
        label="Média (dias)",
    )
    ax2.bar(
        x + w,
        sub_h["major_p90_dias"],
        width=w,
        color=PALETTE["crimson"],
        alpha=0.82,
        label="Percentil 90 (dias)",
    )
    for xv, med_v, mean_v, p90_v in zip(
        x,
        sub_h["major_mediana_dias_dijkstra"],
        sub_h["major_media_dias_dijkstra"],
        sub_h["major_p90_dias"],
    ):
        ax2.text(xv - w, med_v + 0.5, f"{med_v:.0f}", ha="center", va="bottom", fontsize=7.6, color=PALETTE["navy"])
        ax2.text(xv, mean_v + 0.5, f"{mean_v:.0f}", ha="center", va="bottom", fontsize=7.6, color="#92400E")
        ax2.text(xv + w, p90_v + 0.5, f"{p90_v:.0f}", ha="center", va="bottom", fontsize=7.6, color=PALETTE["crimson"])

    ax2.set_xticks(x)
    ax2.set_xticklabels(
        [f"h={int(h)}\n({pct0:.0f}% T=0)" for h, pct0 in zip(x, sub_h["major_pct_instantaneo"])],
        fontsize=8.6,
    )
    ax2.set_xlabel("Profundidade em saltos (com % de queda instantânea $T=0$)")
    ax2.set_ylabel("Tempo de chegada da falha — Major (dias)")
    ax2.set_title("(b) Amortecimento Temporal por Camada de Saltos")
    ax2.set_ylim(0, sub_h["major_p90_dias"].max() * 1.22)
    ax2.legend(loc="upper left", fontsize=8.4)

    fig.suptitle(
        "Eixo 2B — Quanto Tempo Demora a Queda? Curvas Temporais e Amortecimento em Profundidade",
        fontsize=13.0,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig07_curvas_temporais_queda")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


def plot_validacao_osv_paradoxo(
    df_vulns: pd.DataFrame, df_paradox: pd.DataFrame
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4))

    # (a) Janelas históricas reais de exposição (introduced != '0') por severidade no OSV.dev
    v_exp = df_vulns[
        (df_vulns["introduced_version"].astype(str) != "0")
        & df_vulns["exposure_days"].notna()
        & (df_vulns["exposure_days"] > 0)
    ].copy()
    sev_order = ["CRITICAL", "HIGH", "MODERATE", "LOW"]
    sev_labels = ["Crítica", "Alta", "Moderada", "Baixa"]
    sev_colors = [PALETTE["crimson"], PALETTE["red"], PALETTE["amber"], PALETTE["blue"]]

    box_data = [v_exp[v_exp["severity_label"] == s]["exposure_days"].to_numpy() for s in sev_order]
    bp = ax1.boxplot(
        box_data,
        positions=np.arange(len(sev_order)),
        widths=0.52,
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="white", linewidth=2.2),
        whiskerprops=dict(color="#475569", linewidth=1.1),
        capprops=dict(color="#475569", linewidth=1.1),
    )
    for patch, color in zip(bp["boxes"], sev_colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.85)
        patch.set_edgecolor("#1E293B")

    for i, arr in enumerate(box_data):
        if len(arr) > 0:
            med = float(np.median(arr))
            ax1.text(
                i,
                np.percentile(arr, 75) * 1.07,
                f"Med: {med:.0f}d\n($n={len(arr)}$)",
                ha="center",
                va="bottom",
                fontsize=8.2,
                color="#0F172A",
            )

    ax1.set_xticks(np.arange(len(sev_order)))
    ax1.set_xticklabels(sev_labels)
    ax1.set_ylabel("Janela histórica de exposição até correção (dias)")
    ax1.set_title("(a) Exposição Real de CVEs no PyPI (OSV.dev, $v_{\\mathrm{intro}} \\neq 0$)")
    ax1.set_ylim(0, max(np.percentile(a, 90) for a in box_data if len(a) > 0) * 1.25)

    # (b) Paradoxo do Pinning em Hubs com CVEs (eixo Y log p/ acomodar pyasn1=102d sem esmagar o resto!)
    sub_p = df_paradox[(df_paradox["total_mand_dependents"] >= 15) & (df_paradox["lag_mediano_remediacao_dias"] > 0)].copy()
    x_prot = sub_p["pct_protegidos_major_t0"].to_numpy()
    y_lag = sub_p["lag_mediano_remediacao_dias"].to_numpy()
    sz = 36 + sub_p["total_mand_dependents"].to_numpy() * 1.45
    cves = sub_p["cve_count"].to_numpy()

    sc = ax2.scatter(
        x_prot,
        y_lag,
        s=sz,
        c=np.log10(cves + 1),
        cmap="YlOrRd",
        alpha=0.88,
        edgecolors="#1E293B",
        linewidths=0.65,
    )
    cbar = fig.colorbar(sc, ax=ax2, pad=0.02)
    cbar.set_label(r"$\log_{10}(\mathrm{CVEs} + 1)$", fontsize=9.5)

    ax2.set_yscale("log")

    # Rótulos manuais sem sobreposição nos hubs mais relevantes
    manual_p = {
        "pyasn1": (-16, -2, "right"),
        "tornado": (12, 6, "left"),
        "grpcio": (-14, 18, "right"),
        "cryptography": (-14, 22, "right"),
        "protobuf": (-14, 10, "right"),
        "requests": (-16, 16, "right"),
        "urllib3": (-18, -14, "right"),
        "idna": (-16, -18, "right"),
        "numpy": (12, 10, "left"),
    }
    sub_idx = sub_p.set_index("node_id")
    for pkg, (dx, dy, ha) in manual_p.items():
        if pkg not in sub_idx.index:
            continue
        r = sub_idx.loc[pkg]
        ax2.annotate(
            f"{pkg} ({int(r['cve_count'])} CVEs, {r['lag_mediano_remediacao_dias']:.0f}d)",
            xy=(r["pct_protegidos_major_t0"], r["lag_mediano_remediacao_dias"]),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=8.0,
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#CBD5E1", lw=0.6, alpha=0.92),
            arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.75),
        )

    ax2.set_xlabel("Dependentes protegidos em $t=0$ por Capping/Pinning (%)")
    ax2.set_ylabel("Atraso mediano p/ absorver atualização/patch (dias — log)")
    ax2.set_title("(b) Paradoxo do Pinning em Pacotes Vulneráveis ($\\geq 15$ dep.)")
    ax2.set_xlim(-2, 108)
    ax2.set_ylim(1.2, 180)

    fig.suptitle(
        "Eixo 2B — Validação Histórica (OSV.dev) e o Trade-Off Temporal do Version Pinning",
        fontsize=13.0,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig08_validacao_osv_paradoxo_pinning")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


# ---------------------------------------------------------------------------
# Execução Principal
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 4B — DINÂMICA TEMPORAL DE QUEDA (PEP 508 + DIJKSTRA + SI + OSV)")
    print("=" * 78)

    G_full = nx.read_graphml(DATA_DIR / "rede_pypi.graphml")
    df_edges = pd.read_csv(DATA_DIR / "arestas.csv")
    df_vulns = pd.read_csv(DATA_DIR / "osv_vulns.csv")
    df_cent = pd.read_csv(TAB_DIR / "nos_centralidades.csv")

    G_mand = nx.DiGraph()
    G_mand.add_nodes_from(G_full.nodes(data=True))
    G_mand.add_edges_from(
        (u, v, d) for u, v, d in G_full.edges(data=True) if d.get("is_mandatory")
    )

    cadence_map = dict(zip(df_cent["node_id"], df_cent["median_release_interval_days"]))
    cent_idx = df_cent.set_index("node_id")

    # 1. Regimes PEP 508 por domínio e por k-core (TEMP-01)
    print("[*] 1. Analisando anatomia dos regimes PEP 508 por domínio e k-core...")
    df_em = df_edges[df_edges["is_mandatory"]].merge(
        df_cent[["node_id", "domain", "k_core"]], left_on="source", right_on="node_id", how="left"
    )
    reg_dom = pd.crosstab(df_em["domain"], df_em["coupling_regime"])
    reg_dom["total"] = reg_dom.sum(axis=1)
    for c in ("unpinned", "capped", "pinned"):
        reg_dom[f"pct_{c}"] = (100.0 * reg_dom.get(c, 0) / reg_dom["total"]).round(2)
    reg_dom.reset_index().to_csv(TAB_DIR / "regimes_por_dominio_e_kcore.csv", index=False)

    # 2. Subgrafos de Queda Instantânea (T=0) + Dijkstra Temporal (TEMP-01 & TEMP-02)
    print("[*] 2. Calculando queda instantânea (T=0) vs. retardada (T>0) e Dijkstra temporal...")
    G_imp_minor = build_reverse_impact_graph(G_mand, cadence_map, scenario="minor_patch", wait_factor=0.5)
    G_imp_major = build_reverse_impact_graph(G_mand, cadence_map, scenario="major", wait_factor=0.5)
    G_imp_major_fullcycle = build_reverse_impact_graph(G_mand, cadence_map, scenario="major", wait_factor=1.0)
    G_full_rev = G_full.reverse(copy=False)

    top_hubs_df = df_cent.sort_values("upstream_dependents", ascending=False).head(25)
    imp_rows = []
    time_rows = []
    hop_records: list[dict[str, Any]] = []

    t_marks = [0, 7, 30, 90, 180, 365]
    G_mand_rev = G_mand.reverse(copy=False)

    for _, r in top_hubs_df.iterrows():
        hub = r["node_id"]
        d_min = temporal_dijkstra(G_imp_minor, hub)
        d_maj = temporal_dijkstra(G_imp_major, hub)
        d_maj_fc = temporal_dijkstra(G_imp_major_fullcycle, hub)
        tot_mand = len(d_maj)
        assert tot_mand == int(r["upstream_dependents"]), f"Inconsistência em {hub}!"

        inst_min = sum(1 for t in d_min.values() if t == 0.0)
        del_min = tot_mand - inst_min
        inst_maj = sum(1 for t in d_maj.values() if t == 0.0)
        del_maj = tot_mand - inst_maj
        assert inst_min + del_min == tot_mand
        assert inst_maj + del_maj == tot_mand

        # Dependentes adicionais apenas via arestas `extra` em G_full
        full_reach = nx.descendants(G_full_rev, hub)
        extra_only = len(full_reach - set(d_maj.keys()))

        times_maj = np.array(sorted(d_maj.values()), dtype=float)
        times_maj_delayed = times_maj[times_maj > 0.0]
        times_maj_fc = np.array(sorted(d_maj_fc.values()), dtype=float)
        times_min = np.array(sorted(d_min.values()), dtype=float)

        def q_time(arr: np.ndarray, q: float) -> float:
            return round(float(np.percentile(arr, q)), 2) if len(arr) > 0 else 0.0

        imp_rows.append(
            {
                "node_id": hub,
                "total_mand_dependents": tot_mand,
                "instant_minor_patch": inst_min,
                "delayed_minor_patch": del_min,
                "pct_instant_minor_patch": round(100.0 * inst_min / tot_mand, 2),
                "instant_major": inst_maj,
                "delayed_major": del_maj,
                "pct_instant_major": round(100.0 * inst_maj / tot_mand, 2),
                "pct_protegidos_major_t0": round(100.0 * del_maj / tot_mand, 2),
                "extra_only_dependents": extra_only,
                "mediana_dias_retardados_major": round(float(np.median(times_maj_delayed)), 2) if len(times_maj_delayed) > 0 else 0.0,
                "T50_major_dias": q_time(times_maj, 50),
                "T90_major_dias": q_time(times_maj, 90),
                "T90_major_fullcycle_dias": q_time(times_maj_fc, 90),
                "T90_minor_dias": q_time(times_min, 90),
                "cve_count": int(r["cve_count"]),
            }
        )

        # Curva discreta F(t) para marcos t_marks (cenário Major e Minor)
        t_row: dict[str, Any] = {"node_id": hub, "total_mand_dependents": tot_mand}
        for tm in t_marks:
            t_row[f"major_pct_t{tm}d"] = round(100.0 * float(np.mean(times_maj <= tm)), 2)
            t_row[f"minor_pct_t{tm}d"] = round(100.0 * float(np.mean(times_min <= tm)), 2)
        t_row["T50_major_d"] = q_time(times_maj, 50)
        t_row["T90_major_d"] = q_time(times_maj, 90)
        time_rows.append(t_row)

        # Tempo de chegada por profundidade de salto (h = 1, 2, 3, ...)
        hop_dists = nx.single_source_shortest_path_length(G_mand_rev, hub)
        for dep, h in hop_dists.items():
            if h == 0:
                continue
            hop_records.append(
                {
                    "hub": hub,
                    "dependent": dep,
                    "hop": h,
                    "t_major": d_maj[dep],
                    "t_minor": d_min[dep],
                }
            )

    df_imp = pd.DataFrame(imp_rows)
    df_imp.to_csv(TAB_DIR / "impacto_instantaneo_vs_retardado.csv", index=False)

    df_time = pd.DataFrame(time_rows)
    df_time.to_csv(TAB_DIR / "tempo_chegada_hubs.csv", index=False)

    # Agregação por camada de salto (hop)
    df_hop_raw = pd.DataFrame(hop_records)
    hop_summary = []
    for h_val, grp in df_hop_raw.groupby("hop"):
        hop_summary.append(
            {
                "hop": int(h_val),
                "n_pares": int(len(grp)),
                "major_pct_instantaneo": round(100.0 * float((grp["t_major"] == 0.0).mean()), 2),
                "major_mediana_dias_dijkstra": round(float(grp["t_major"].median()), 2),
                "major_media_dias_dijkstra": round(float(grp["t_major"].mean()), 2),
                "major_p90_dias": round(float(grp["t_major"].quantile(0.90)), 2),
                "minor_pct_instantaneo": round(100.0 * float((grp["t_minor"] == 0.0).mean()), 2),
                "minor_media_dias_dijkstra": round(float(grp["t_minor"].mean()), 2),
            }
        )
    df_hops = pd.DataFrame(hop_summary).sort_values("hop")
    df_hops.to_csv(TAB_DIR / "tempo_por_salto_hops.csv", index=False)

    # 3. Simulação Estocástica SI Heterogênea (Monte Carlo, TEMP-03)
    print(f"[*] 3. Executando simulação SI estocástica ({MC_TEMP_RUNS} Monte Carlo por hub-chave)...")
    selected_hubs = [
        "numpy",
        "typing-extensions",
        "requests",
        "cryptography",
        "urllib3",
        "pydantic-core",
    ]
    selected_hubs = [h for h in selected_hubs if h in G_mand]
    t_grid = np.linspace(0, 365, 184)  # passos de ~2 dias

    hub_curves_major: dict[str, dict[str, np.ndarray]] = {}
    for idx_h, hub in enumerate(selected_hubs):
        mean_c, p05, p50, p95 = stochastic_si_monte_carlo(
            G_mand, cadence_map, hub, scenario="major", t_grid=t_grid, n_runs=MC_TEMP_RUNS, seed=RNG_SEED + idx_h
        )
        # Verificação de monotonicidade
        assert np.all(np.diff(mean_c) >= -1e-12), f"Curva não-monotônica para {hub}!"
        hub_curves_major[hub] = {"mean": mean_c, "p05": p05, "p50": p50, "p95": p95}

    # 4. Validação Histórica Real OSV.dev + Paradoxo do Pinning (TEMP-04)
    print("[*] 4. Calculando validação histórica OSV.dev e Paradoxo do Pinning...")
    v_non0 = df_vulns[
        (df_vulns["introduced_version"].astype(str) != "0") & df_vulns["exposure_days"].notna()
    ]
    v_all = df_vulns[df_vulns["exposure_days"].notna()]
    d2f = df_vulns["disclosure_to_fix_days"].dropna()

    osv_val_rows = [
        {
            "recorte": "CVEs c/ introdução explícita (introduced != 0)",
            "n": int(len(v_non0)),
            "mediana_dias": round(float(v_non0["exposure_days"].median()), 1),
            "p25_dias": round(float(v_non0["exposure_days"].quantile(0.25)), 1),
            "p75_dias": round(float(v_non0["exposure_days"].quantile(0.75)), 1),
            "media_dias": round(float(v_non0["exposure_days"].mean()), 1),
        },
        {
            "recorte": "Todas CVEs c/ data (inclui introduced == 0)",
            "n": int(len(v_all)),
            "mediana_dias": round(float(v_all["exposure_days"].median()), 1),
            "p25_dias": round(float(v_all["exposure_days"].quantile(0.25)), 1),
            "p75_dias": round(float(v_all["exposure_days"].quantile(0.75)), 1),
            "media_dias": round(float(v_all["exposure_days"].mean()), 1),
        },
        {
            "recorte": "Tempo Divulgação -> Patch (disclosure_to_fix)",
            "n": int(len(d2f)),
            "mediana_dias": round(float(d2f.median()), 1),
            "p25_dias": round(float(d2f.quantile(0.25)), 1),
            "p75_dias": round(float(d2f.quantile(0.75)), 1),
            "media_dias": round(float(d2f.mean()), 1),
        },
    ]
    for sev in ("CRITICAL", "HIGH", "MODERATE", "LOW"):
        sub_s = v_non0[v_non0["severity_label"] == sev]["exposure_days"]
        if len(sub_s) > 0:
            osv_val_rows.append(
                {
                    "recorte": f"Severidade {sev} (introduced != 0)",
                    "n": int(len(sub_s)),
                    "mediana_dias": round(float(sub_s.median()), 1),
                    "p25_dias": round(float(sub_s.quantile(0.25)), 1),
                    "p75_dias": round(float(sub_s.quantile(0.75)), 1),
                    "media_dias": round(float(sub_s.mean()), 1),
                }
            )
    df_osv_val = pd.DataFrame(osv_val_rows)
    df_osv_val.to_csv(TAB_DIR / "validacao_historica_osv.csv", index=False)

    # Paradoxo do Pinning em todos os pacotes vulneráveis com >= 10 dependentes
    vuln_hubs = df_cent[(df_cent["cve_count"] > 0) & (df_cent["upstream_dependents"] >= 10)]
    paradox_rows = []
    for _, r in vuln_hubs.iterrows():
        hub = r["node_id"]
        d_maj = temporal_dijkstra(G_imp_major, hub)
        d_min = temporal_dijkstra(G_imp_minor, hub)
        tot = len(d_maj)
        if tot == 0:
            continue
        delayed_maj = [t for t in d_maj.values() if t > 0]
        delayed_min = [t for t in d_min.values() if t > 0]
        paradox_rows.append(
            {
                "node_id": hub,
                "cve_count": int(r["cve_count"]),
                "cve_high_critical_count": int(r["cve_high_critical_count"]),
                "total_mand_dependents": tot,
                "pct_protegidos_major_t0": round(100.0 * len(delayed_maj) / tot, 2),
                "pct_protegidos_minor_t0": round(100.0 * len(delayed_min) / tot, 2),
                "lag_mediano_remediacao_dias": round(float(np.median(delayed_maj)), 2) if delayed_maj else 0.0,
                "lag_media_geral_dias": round(float(np.mean(list(d_maj.values()))), 2),
            }
        )
    df_paradox = pd.DataFrame(paradox_rows).sort_values("total_mand_dependents", ascending=False)
    df_paradox.to_csv(TAB_DIR / "paradoxo_pinning_hubs_cve.csv", index=False)

    # 5. Figuras
    print("[*] 5. Gerando visualizações temporais (fig06, fig07, fig08)...")
    plot_instantaneo_vs_retardado(df_edges, df_cent, df_imp)
    plot_curvas_temporais(t_grid, hub_curves_major, df_hops, selected_hubs)
    plot_validacao_osv_paradoxo(df_vulns, df_paradox)

    # Saída resumida
    print("\n" + "=" * 78)
    print("TOP 15 HUBS — QUEDA INSTANTÂNEA (T=0) vs. RETARDADA (T>0) E T50/T90")
    print("=" * 78)
    print(
        df_imp[
            [
                "node_id",
                "total_mand_dependents",
                "pct_instant_minor_patch",
                "pct_instant_major",
                "mediana_dias_retardados_major",
                "T50_major_dias",
                "T90_major_dias",
                "extra_only_dependents",
            ]
        ]
        .head(15)
        .to_string(index=False)
    )

    print("\n" + "=" * 78)
    print("TEMPO DE CHEGADA POR CAMADA DE SALTOS (HOPS) — TOP 25 HUBS")
    print("=" * 78)
    print(df_hops.to_string(index=False))

    print("\n" + "=" * 78)
    print("VALIDAÇÃO HISTÓRICA REAL — OSV.dev")
    print("=" * 78)
    print(df_osv_val.to_string(index=False))

    print(f"\n[✔] Fase 4B executada em {time.time() - t0:.2f} s.")


if __name__ == "__main__":
    main()
