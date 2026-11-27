#!/usr/bin/env python3
"""
Fase 4A (Plano 04-01) — Percolação, Cascade Blast Radius e Exposição Real a CVEs.

Requisitos cobertos: RES-01, RES-02, RES-03
Entradas:
  - projetoFinal/dados/rede_pypi.graphml
  - projetoFinal/tabelas/nos_centralidades.csv
Saídas:
  - projetoFinal/tabelas/percolacao_resumo.csv
  - projetoFinal/tabelas/blast_radius_top20.csv
  - projetoFinal/tabelas/cascata_acumulada.csv
  - projetoFinal/tabelas/exposicao_real_cves.csv
  - projetoFinal/figuras/fig04_percolacao_ataques.png (.pdf)
  - projetoFinal/figuras/fig05_cascata_blast_radius.png (.pdf)
"""

from __future__ import annotations

import time
from typing import Any

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from estilo_figuras import (
    PALETTE,
    ROOT_DIR,
    TAB_DIR,
    aplicar_estilo_cientifico,
    salvar_figura,
)

DATA_DIR = ROOT_DIR / "dados"
MC_RUNS = 30
RNG_SEED = 42


# ---------------------------------------------------------------------------
# Percolação Exata via Union-Find Reverso (O((V+E) alpha(V)) por curva inteira!)
# ---------------------------------------------------------------------------
def percolation_curve_exact(
    adj_undir: dict[int, list[int]], removal_order: list[int], n: int
) -> np.ndarray:
    """
    Retorna array S de tamanho n+1 onde S[q] = |LWCC após remover q nós| / n.
    Adiciona nós na ordem reversa de remoção via Disjoint Set Union (Union-Find).
    """
    parent = list(range(n))
    size = [1] * n
    active = [False] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    lwcc_after_removed = np.zeros(n + 1, dtype=float)
    # Após remover todos os n nós, LWCC = 0
    lwcc_after_removed[n] = 0.0
    max_comp = 0

    for step_rev, u in enumerate(reversed(removal_order), start=1):
        # Agora existem step_rev nós ativos => q = n - step_rev nós removidos
        active[u] = True
        if max_comp < 1:
            max_comp = 1
        for v in adj_undir[u]:
            if active[v]:
                ru, rv = find(u), find(v)
                if ru != rv:
                    if size[ru] < size[rv]:
                        ru, rv = rv, ru
                    parent[rv] = ru
                    size[ru] += size[rv]
                    if size[ru] > max_comp:
                        max_comp = size[ru]
        q_removed = n - step_rev
        lwcc_after_removed[q_removed] = max_comp / n

    return lwcc_after_removed


def schneider_R(curve: np.ndarray) -> float:
    """Índice de robustez R de Schneider et al. (PNAS 2011): (1/N) sum_{q=1}^N S(q/N)."""
    n = len(curve) - 1
    return float(np.sum(curve[1:]) / n)


def collapse_threshold(curve: np.ndarray, target_frac: float) -> float:
    """Fração f de nós removidos até S(f) cair abaixo de target_frac."""
    n = len(curve) - 1
    idx = np.where(curve < target_frac)[0]
    return float(idx[0] / n) if len(idx) > 0 else 1.0


# ---------------------------------------------------------------------------
# Cascata Transitiva (Grafo Reverso G^T)
# ---------------------------------------------------------------------------
def cumulative_cascade(
    reach_sets: dict[str, set[str]], order: list[str], k_max: int, n: int
) -> np.ndarray:
    """Fração do ecossistema quebrada (incluindo os próprios nós falhos) ao falhar os k primeiros nós."""
    broken: set[str] = set()
    fracs = np.zeros(k_max + 1, dtype=float)
    for k in range(1, k_max + 1):
        broken.update(reach_sets[order[k - 1]])
        fracs[k] = len(broken) / n
    return fracs


def greedy_max_cascade(reach_sets: dict[str, set[str]], k_max: int, n: int) -> tuple[np.ndarray, list[str]]:
    """
    Ataque adversarial ótimo guloso (Greedy Max-Cover): a cada passo escolhe o nó
    que derruba o maior número de pacotes ainda intactos.
    """
    broken: set[str] = set()
    chosen: list[str] = []
    fracs = np.zeros(k_max + 1, dtype=float)
    remaining = {u: set(s) for u, s in reach_sets.items()}

    for k in range(1, k_max + 1):
        best_u = max(remaining.keys(), key=lambda u: len(remaining[u]))
        newly_broken = remaining[best_u]
        chosen.append(best_u)
        broken.update(newly_broken)
        fracs[k] = len(broken) / n
        del remaining[best_u]
        if newly_broken:
            for s in remaining.values():
                s.difference_update(newly_broken)
    return fracs, chosen


# ---------------------------------------------------------------------------
# Visualizações (fig04 e fig05)
# ---------------------------------------------------------------------------
def plot_percolacao(
    f_axis: np.ndarray,
    curves: dict[str, np.ndarray],
    rand_mean: np.ndarray,
    rand_std: np.ndarray,
    df_perc: pd.DataFrame,
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.2, 5.2), gridspec_kw={"width_ratios": [1.65, 1.0]}
    )

    zoom = f_axis <= 0.35
    styles = [
        ("In-Degree", PALETTE["red"], "-", 2.3),
        ("PageRank", PALETTE["orange"], "--", 2.1),
        ("Betweenness", PALETTE["purple"], "-.", 2.1),
        ("CVEs (OSV.dev)", PALETTE["amber"], ":", 2.3),
    ]

    # Falhas aleatórias com banda ±1 DP (30 Monte Carlo)
    ax1.plot(
        f_axis[zoom] * 100,
        rand_mean[zoom] * 100,
        color=PALETTE["teal"],
        linewidth=2.4,
        label=f"Falhas Aleatórias (30 MC, $R={df_perc.loc[df_perc['estrategia']=='Falhas Aleatórias','R_schneider'].values[0]:.3f}$)",
    )
    ax1.fill_between(
        f_axis[zoom] * 100,
        np.maximum(0, (rand_mean[zoom] - 1.96 * rand_std[zoom]) * 100),
        np.minimum(100, (rand_mean[zoom] + 1.96 * rand_std[zoom]) * 100),
        color=PALETTE["teal"],
        alpha=0.18,
    )

    for name, color, ls, lw in styles:
        r_val = df_perc.loc[df_perc["estrategia"] == name, "R_schneider"].values[0]
        ax1.plot(
            f_axis[zoom] * 100,
            curves[name][zoom] * 100,
            color=color,
            linestyle=ls,
            linewidth=lw,
            label=f"Ataque: {name} ($R={r_val:.3f}$)",
        )

    ax1.axhline(10.0, color=PALETTE["slate"], linestyle=":", linewidth=1.0, alpha=0.65)
    ax1.text(23.5, 11.8, "Limiar de colapso ($S < 10\\%$)", fontsize=8.5, color=PALETTE["slate"])
    ax1.set_xlabel("Fração de pacotes removidos $f$ (%)")
    ax1.set_ylabel("Tamanho relativo do LWCC $S(f)$ (%)")
    ax1.set_title("(a) Degradação do Maior Componente Conexo sob Remoção")
    ax1.set_xlim(0, 35)
    ax1.set_ylim(0, 92)
    ax1.legend(loc="upper right", fontsize=8.4)

    # Painel (b): Comparação direta do Índice de Robustez R de Schneider
    df_bar = df_perc.sort_values("R_schneider", ascending=True)
    bar_colors = [
        PALETTE["teal"] if e == "Falhas Aleatórias" else
        PALETTE["red"] if e == "In-Degree" else
        PALETTE["orange"] if e == "PageRank" else
        PALETTE["purple"] if e == "Betweenness" else PALETTE["amber"]
        for e in df_bar["estrategia"]
    ]
    y = np.arange(len(df_bar))
    ax2.barh(y, df_bar["R_schneider"], color=bar_colors, alpha=0.88, height=0.58)
    ax2.set_yticks(y)
    ax2.set_yticklabels(df_bar["estrategia"])
    ax2.set_xlabel("Índice de Robustez de Schneider ($R$)")
    ax2.set_title("(b) Robustez Global ($R$ menor = mais frágil)")
    for i, (r_val, fc10) in enumerate(zip(df_bar["R_schneider"], df_bar["f_colapso_10pct"])):
        ax2.text(r_val + 0.008, i, f"$R={r_val:.3f}$ ($f_{{10}}={fc10*100:.1f}\\%$)", va="center", fontsize=8.4, color="#1E293B")
    ax2.set_xlim(0, df_bar["R_schneider"].max() * 1.48)

    fig.suptitle(
        "Eixo 2A — Percolação em $G_{\\mathrm{mand}}$: Robustez a Falhas Aleatórias vs. Fragilidade a Ataques",
        fontsize=13.2,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig04_percolacao_ataques")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


def plot_cascata_blast_radius(
    k_axis: np.ndarray,
    n: int,
    casc_curves: dict[str, np.ndarray],
    rand_c_mean: np.ndarray,
    rand_c_std: np.ndarray,
    df_expo: pd.DataFrame,
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.2, 5.2), gridspec_kw={"width_ratios": [1.55, 1.0]}
    )

    x_pct = 100.0 * k_axis / n
    ax1.plot(
        x_pct,
        rand_c_mean * 100,
        color=PALETTE["teal"],
        linewidth=2.3,
        label="Falhas Aleatórias (30 MC)",
    )
    ax1.fill_between(
        x_pct,
        np.maximum(0, (rand_c_mean - 1.96 * rand_c_std) * 100),
        np.minimum(100, (rand_c_mean + 1.96 * rand_c_std) * 100),
        color=PALETTE["teal"],
        alpha=0.18,
    )

    c_styles = [
        ("Greedy Max-Cover (Pior Caso)", PALETTE["crimson"], "-", 2.5),
        ("Top Alcance Transitivo", PALETTE["red"], "--", 2.1),
        ("Top In-Degree", PALETTE["orange"], "-.", 2.0),
        ("Top CVEs (OSV.dev)", PALETTE["amber"], ":", 2.3),
    ]
    for name, color, ls, lw in c_styles:
        ax1.plot(
            x_pct,
            casc_curves[name] * 100,
            color=color,
            linestyle=ls,
            linewidth=lw,
            label=name,
        )

    # Anotações de marcos críticos (1% = 16 pacotes; 5% = 80 pacotes)
    k_1pct = int(round(0.01 * n))
    val_greedy_1pct = casc_curves["Greedy Max-Cover (Pior Caso)"][k_1pct] * 100
    ax1.scatter([1.0], [val_greedy_1pct], color=PALETTE["crimson"], s=45, zorder=5)
    ax1.annotate(
        f"1% atacados ({k_1pct} nós)\nderruba {val_greedy_1pct:.1f}% da rede!",
        xy=(1.0, val_greedy_1pct),
        xytext=(2.3, val_greedy_1pct - 12),
        fontsize=8.6,
        fontweight="bold",
        color=PALETTE["crimson"],
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=PALETTE["crimson"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["crimson"], lw=1.0),
    )

    ax1.set_xlabel("Pacotes comprometidos inicialmente (% da rede)")
    ax1.set_ylabel("Fração do ecossistema derrubada em cascata (%)")
    ax1.set_title("(a) Cascata Transitiva Acumulada ($G_{\\mathrm{mand}}^T$)")
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 95)
    ax1.legend(loc="lower right", fontsize=8.4)

    # Painel (b): Exposição Real a CVEs Existentes no OSV.dev (Direta vs Transitiva)
    sub_e = df_expo[df_expo["escopo"].isin(["G_mand (Todas CVEs)", "G_mand (High/Critical)", "G_full (Todas CVEs)"])]
    x_pos = np.arange(len(sub_e))
    w = 0.56
    p0 = sub_e["pct_proprio_cve"].to_numpy()
    p1 = sub_e["pct_exp_direta_h1"].to_numpy()
    p2 = sub_e["pct_exp_transitiva_h2"].to_numpy()

    ax2.bar(x_pos, p0, width=w, color=PALETTE["crimson"], label="Vulnerável diretamente ($h=0$)")
    ax2.bar(x_pos, p1, width=w, bottom=p0, color=PALETTE["orange"], label="Dependência direta vulnerável ($h=1$)")
    ax2.bar(x_pos, p2, width=w, bottom=p0 + p1, color=PALETTE["amber"], alpha=0.88, label="Exposição transitiva oculta ($h\\geq 2$)")

    for i, tot in enumerate(p0 + p1 + p2):
        ax2.text(i, tot + 1.8, f"{tot:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0F172A")

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(["$G_{\\mathrm{mand}}$\n(Todas CVEs)", "$G_{\\mathrm{mand}}$\n(High/Critical)", "$G_{\\mathrm{full}}$\n(c/ Extras)"])
    ax2.set_ylabel("Fração do ecossistema exposta (%)")
    ax2.set_title("(b) Exposição Real a Vulnerabilidades (OSV.dev)")
    ax2.set_ylim(0, 105)
    ax2.legend(loc="upper left", fontsize=8.0)

    fig.suptitle(
        "Eixo 2A — Efeito Dominó (Blast Radius) e Exposição Real a CVEs na Cadeia de Suprimentos",
        fontsize=13.2,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig05_cascata_blast_radius")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


# ---------------------------------------------------------------------------
# Execução Principal
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 4A — PERCOLAÇÃO, CASCADE BLAST RADIUS E EXPOSIÇÃO REAL A CVEs")
    print("=" * 78)

    G_full = nx.read_graphml(DATA_DIR / "rede_pypi.graphml")
    df_cent = pd.read_csv(TAB_DIR / "nos_centralidades.csv")

    G_mand = nx.DiGraph()
    G_mand.add_nodes_from(G_full.nodes(data=True))
    G_mand.add_edges_from(
        (u, v, d) for u, v, d in G_full.edges(data=True) if d.get("is_mandatory")
    )

    nodes = sorted(G_mand.nodes())
    n = len(nodes)
    node_to_idx = {u: i for i, u in enumerate(nodes)}

    U_mand = G_mand.to_undirected()
    adj_undir: dict[int, list[int]] = {i: [] for i in range(n)}
    for u, v in U_mand.edges():
        iu, iv = node_to_idx[u], node_to_idx[v]
        adj_undir[iu].append(iv)
        adj_undir[iv].append(iu)

    # 1. Percolação (RES-01)
    print(f"[*] 1. Simulando percolação exata (5 estratégias + {MC_RUNS} execuções Monte Carlo)...")
    orders_str = {
        "In-Degree": df_cent.sort_values(["in_degree", "upstream_dependents"], ascending=False)["node_id"].tolist(),
        "PageRank": df_cent.sort_values("pagerank", ascending=False)["node_id"].tolist(),
        "Betweenness": df_cent.sort_values(["betweenness", "in_degree"], ascending=False)["node_id"].tolist(),
        "CVEs (OSV.dev)": df_cent.sort_values(["cve_count", "upstream_dependents"], ascending=False)["node_id"].tolist(),
    }

    curves: dict[str, np.ndarray] = {}
    for name, ord_names in orders_str.items():
        ord_idx = [node_to_idx[u] for u in ord_names]
        curves[name] = percolation_curve_exact(adj_undir, ord_idx, n)

    rng = np.random.default_rng(RNG_SEED)
    rand_curves = np.zeros((MC_RUNS, n + 1), dtype=float)
    base_idx = np.arange(n)
    for r in range(MC_RUNS):
        perm = rng.permutation(base_idx).tolist()
        rand_curves[r] = percolation_curve_exact(adj_undir, perm, n)

    rand_mean = rand_curves.mean(axis=0)
    rand_std = rand_curves.std(axis=0, ddof=1)
    r_rand_vals = [schneider_R(rand_curves[r]) for r in range(MC_RUNS)]

    lwcc0 = curves["In-Degree"][0]  # 0.8609
    perc_rows = [
        {
            "estrategia": "Falhas Aleatórias",
            "R_schneider": round(float(np.mean(r_rand_vals)), 4),
            "R_dp": round(float(np.std(r_rand_vals, ddof=1)), 4),
            "S_apos_1pct": round(float(rand_mean[int(round(0.01 * n))]), 4),
            "S_apos_5pct": round(float(rand_mean[int(round(0.05 * n))]), 4),
            "S_apos_10pct": round(float(rand_mean[int(round(0.10 * n))]), 4),
            "f_metade_lwcc": round(collapse_threshold(rand_mean, lwcc0 * 0.5), 4),
            "f_colapso_10pct": round(collapse_threshold(rand_mean, 0.10), 4),
        }
    ]
    for name, c in curves.items():
        perc_rows.append(
            {
                "estrategia": name,
                "R_schneider": round(schneider_R(c), 4),
                "R_dp": 0.0,
                "S_apos_1pct": round(float(c[int(round(0.01 * n))]), 4),
                "S_apos_5pct": round(float(c[int(round(0.05 * n))]), 4),
                "S_apos_10pct": round(float(c[int(round(0.10 * n))]), 4),
                "f_metade_lwcc": round(collapse_threshold(c, lwcc0 * 0.5), 4),
                "f_colapso_10pct": round(collapse_threshold(c, 0.10), 4),
            }
        )
    df_perc = pd.DataFrame(perc_rows)
    df_perc.to_csv(TAB_DIR / "percolacao_resumo.csv", index=False)

    # 2. Cascade Blast Radius (RES-02)
    print("[*] 2. Calculando Cascade Blast Radius (nó único e cascata acumulada em G_mand^T)...")
    G_rev = G_mand.reverse(copy=False)
    reach_sets: dict[str, set[str]] = {}
    blast_rows = []
    cent_idx = df_cent.set_index("node_id")

    for v in nodes:
        dists = nx.single_source_shortest_path_length(G_rev, v)
        reach_sets[v] = set(dists.keys())  # inclui o próprio v (h=0)
        direct_h1 = sum(1 for d in dists.values() if d == 1)
        indirect_h2 = sum(1 for d in dists.values() if d >= 2)
        total_up = direct_h1 + indirect_h2
        max_h = max(dists.values()) if dists else 0
        blast_rows.append(
            {
                "node_id": v,
                "blast_direto_h1": direct_h1,
                "blast_indireto_h2plus": indirect_h2,
                "blast_dependentes_total": total_up,
                "blast_com_proprio": total_up + 1,
                "blast_pct_rede": round(100.0 * total_up / (n - 1), 2),
                "profundidade_cascata_max": max_h,
                "cve_count": int(cent_idx.loc[v, "cve_count"]),
                "downloads_30d": int(cent_idx.loc[v, "downloads_30d"]),
            }
        )
    df_blast = pd.DataFrame(blast_rows).sort_values("blast_dependentes_total", ascending=False)
    df_blast.head(20).to_csv(TAB_DIR / "blast_radius_top20.csv", index=False)

    k_max = int(round(0.10 * n))  # até 10% da rede (160 nós)
    k_axis = np.arange(k_max + 1)

    greedy_curve, greedy_order = greedy_max_cascade(reach_sets, k_max, n)
    casc_curves = {
        "Greedy Max-Cover (Pior Caso)": greedy_curve,
        "Top Alcance Transitivo": cumulative_cascade(
            reach_sets, df_blast["node_id"].tolist(), k_max, n
        ),
        "Top In-Degree": cumulative_cascade(reach_sets, orders_str["In-Degree"], k_max, n),
        "Top PageRank": cumulative_cascade(reach_sets, orders_str["PageRank"], k_max, n),
        "Top CVEs (OSV.dev)": cumulative_cascade(
            reach_sets, orders_str["CVEs (OSV.dev)"], k_max, n
        ),
    }

    rand_casc = np.zeros((MC_RUNS, k_max + 1), dtype=float)
    for r in range(MC_RUNS):
        perm_names = [nodes[i] for i in rng.permutation(base_idx)]
        rand_casc[r] = cumulative_cascade(reach_sets, perm_names, k_max, n)
    rand_c_mean = rand_casc.mean(axis=0)
    rand_c_std = rand_casc.std(axis=0, ddof=1)

    # Tabela de marcos de cascata (k = 1, 5, 10, 16 [1%], 32 [2%], 80 [5%], 160 [10%])
    milestones = [1, 5, 10, int(round(0.01 * n)), int(round(0.02 * n)), int(round(0.05 * n)), k_max]
    casc_tab_rows = []
    for k in milestones:
        row_m: dict[str, Any] = {"k_nos": k, "pct_atacados": round(100.0 * k / n, 2)}
        for name, arr in casc_curves.items():
            row_m[name] = round(100.0 * float(arr[k]), 2)
        row_m["Falhas Aleatórias (MC)"] = round(100.0 * float(rand_c_mean[k]), 2)
        casc_tab_rows.append(row_m)
    df_casc_tab = pd.DataFrame(casc_tab_rows)
    df_casc_tab.to_csv(TAB_DIR / "cascata_acumulada.csv", index=False)

    # 3. Exposição Real a CVEs Existentes (RES-03)
    print("[*] 3. Calculando exposição direta e transitiva a CVEs reais (OSV.dev)...")
    G_full_rev = G_full.reverse(copy=False)
    cve_all = set(df_cent[df_cent["cve_count"] > 0]["node_id"])
    cve_hc = set(df_cent[df_cent["cve_high_critical_count"] > 0]["node_id"])

    expo_rows = []
    for label, g_r, seed_vulns in [
        ("G_mand (Todas CVEs)", G_rev, cve_all),
        ("G_mand (High/Critical)", G_rev, cve_hc),
        ("G_full (Todas CVEs)", G_full_rev, cve_all),
        ("G_full (High/Critical)", G_full_rev, cve_hc),
    ]:
        # BFS multi-fonte a partir de todos os nós vulneráveis no grafo reverso
        min_dist: dict[str, int] = {}
        frontier = list(seed_vulns)
        for s in frontier:
            min_dist[s] = 0
        dist_lvl = 0
        while frontier:
            dist_lvl += 1
            nxt = []
            for u in frontier:
                for nb in g_r.neighbors(u):
                    if nb not in min_dist:
                        min_dist[nb] = dist_lvl
                        nxt.append(nb)
            frontier = nxt

        n_h0 = sum(1 for d in min_dist.values() if d == 0)
        n_h1 = sum(1 for d in min_dist.values() if d == 1)
        n_h2 = sum(1 for d in min_dist.values() if d >= 2)
        n_tot = len(min_dist)
        expo_rows.append(
            {
                "escopo": label,
                "nos_proprio_cve": n_h0,
                "pct_proprio_cve": round(100.0 * n_h0 / n, 2),
                "nos_exp_direta_h1": n_h1,
                "pct_exp_direta_h1": round(100.0 * n_h1 / n, 2),
                "nos_exp_transitiva_h2": n_h2,
                "pct_exp_transitiva_h2": round(100.0 * n_h2 / n, 2),
                "nos_total_expostos": n_tot,
                "pct_total_expostos": round(100.0 * n_tot / n, 2),
            }
        )
    df_expo = pd.DataFrame(expo_rows)
    df_expo.to_csv(TAB_DIR / "exposicao_real_cves.csv", index=False)

    # 4. Figuras
    f_axis = np.arange(n + 1) / n
    plot_percolacao(f_axis, curves, rand_mean, rand_std, df_perc)
    plot_cascata_blast_radius(k_axis, n, casc_curves, rand_c_mean, rand_c_std, df_expo)

    print("\n" + "=" * 78)
    print("PERCOLAÇÃO — ÍNDICE DE ROBUSTEZ R DE SCHNEIDER E COLAPSO (G_mand)")
    print("=" * 78)
    print(df_perc.to_string(index=False))

    print("\n" + "=" * 78)
    print("CASCATA TRANSITIVA ACUMULADA (% DA REDE DERRUBADA)")
    print("=" * 78)
    print(df_casc_tab.to_string(index=False))
    print(f"\nTop 10 nós do ataque Greedy Max-Cover: {greedy_order[:10]}")

    print("\n" + "=" * 78)
    print("EXPOSIÇÃO REAL A VULNERABILIDADES (OSV.dev)")
    print("=" * 78)
    print(df_expo.to_string(index=False))

    print(f"\n[✔] Fase 4A executada em {time.time() - t0:.2f} s.")


if __name__ == "__main__":
    main()
