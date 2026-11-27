#!/usr/bin/env python3
"""
Fase 5 — Eixo 3: Detecção de Comunidades, Alinhamento Funcional, Homofilia e ForceAtlas2.

Requisitos cobertos: COMM-01, COMM-02, COMM-03
Entradas:
  - projetoFinal/dados/rede_pypi.graphml
  - projetoFinal/dados/arestas.csv
  - projetoFinal/tabelas/nos_centralidades.csv
Saídas:
  - projetoFinal/tabelas/comunidades_algoritmos.csv
  - projetoFinal/tabelas/comunidades_resumo.csv
  - projetoFinal/tabelas/nos_comunidades_cartografia.csv
  - projetoFinal/tabelas/homofilia_assortatividade.csv
  - projetoFinal/tabelas/matriz_mistura_licencas.csv
  - projetoFinal/figuras/fig09_composicao_comunidades.png (.pdf)
  - projetoFinal/figuras/fig10_rede_forceatlas2_comunidades.png (.pdf)
  - projetoFinal/figuras/fig11_rede_forceatlas2_risco.png (.pdf)
"""

from __future__ import annotations

import math
import random
import time
from collections import Counter, defaultdict
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import numpy as np
import pandas as pd
from fa2_modified import ForceAtlas2

from estilo_figuras import (
    DOMAIN_COLORS,
    DOMAIN_LABELS_PT,
    PALETTE,
    ROOT_DIR,
    TAB_DIR,
    aplicar_estilo_cientifico,
    salvar_figura,
)

DATA_DIR = ROOT_DIR / "dados"
RNG_SEED = 42
NULL_COMM_RUNS = 10
PERM_RUNS = 200


# ---------------------------------------------------------------------------
# Métricas de Validação Externa de Comunidades (NMI e ARI exatos em numpy)
# ---------------------------------------------------------------------------
def compute_nmi_ari(labels_a: list[Any], labels_b: list[Any]) -> tuple[float, float]:
    """Calcula NMI (normalização aritmética 2I/(H_a+H_b)) e ARI exatamente em numpy."""
    n = len(labels_a)
    if n == 0:
        return 0.0, 0.0
    ua = {v: i for i, v in enumerate(sorted(set(labels_a), key=str))}
    ub = {v: i for i, v in enumerate(sorted(set(labels_b), key=str))}
    cont = np.zeros((len(ua), len(ub)), dtype=float)
    for a, b in zip(labels_a, labels_b):
        cont[ua[a], ub[b]] += 1.0

    row_sum = cont.sum(axis=1)
    col_sum = cont.sum(axis=0)

    # Entropias e Informação Mútua
    pa = row_sum[row_sum > 0] / n
    pb = col_sum[col_sum > 0] / n
    ha = -float(np.sum(pa * np.log(pa)))
    hb = -float(np.sum(pb * np.log(pb)))

    mi = 0.0
    for i in range(cont.shape[0]):
        for j in range(cont.shape[1]):
            if cont[i, j] > 0:
                pij = cont[i, j] / n
                mi += pij * math.log(pij / ((row_sum[i] / n) * (col_sum[j] / n)))
    nmi = (2.0 * mi / (ha + hb)) if (ha + hb) > 0 else 0.0

    # Adjusted Rand Index (Hubert & Arabie)
    def comb2(arr: np.ndarray) -> float:
        return float(np.sum(arr * (arr - 1.0) / 2.0))

    sum_ij = comb2(cont)
    sum_i = comb2(row_sum)
    sum_j = comb2(col_sum)
    tot_c2 = n * (n - 1.0) / 2.0
    expected = (sum_i * sum_j) / tot_c2 if tot_c2 > 0 else 0.0
    max_idx = 0.5 * (sum_i + sum_j)
    ari = (sum_ij - expected) / (max_idx - expected) if (max_idx - expected) != 0 else 0.0
    return float(nmi), float(ari)


# ---------------------------------------------------------------------------
# Cartografia de Guimerà & Amaral (Nature 2005): z_i e P_i
# ---------------------------------------------------------------------------
def guimera_amaral_roles(
    U: nx.Graph, comm_of: dict[str, int]
) -> dict[str, tuple[float, float, str]]:
    """
    Calcula grau intra-módulo padronizado z_i e coeficiente de participação P_i
    para cada nó de U, classificando nos papéis cartográficos de Guimerà-Amaral.
    """
    mod_nodes: dict[int, list[str]] = defaultdict(list)
    for u, c in comm_of.items():
        mod_nodes[c].append(u)

    k_in_mod: dict[str, int] = {}
    p_coeff: dict[str, float] = {}

    for u in U.nodes():
        ku = U.degree(u)
        if ku == 0:
            k_in_mod[u] = 0
            p_coeff[u] = 0.0
            continue
        mod_counts = Counter(comm_of[v] for v in U.neighbors(u))
        k_in_mod[u] = mod_counts[comm_of[u]]
        p_coeff[u] = 1.0 - sum((cnt / ku) ** 2 for cnt in mod_counts.values())

    # z_i por módulo
    z_score: dict[str, float] = {}
    for c, members in mod_nodes.items():
        vals = np.array([k_in_mod[u] for u in members], dtype=float)
        mu = float(vals.mean())
        sd = float(vals.std(ddof=0))
        for u in members:
            z_score[u] = (k_in_mod[u] - mu) / sd if sd > 1e-9 else 0.0

    roles: dict[str, tuple[float, float, str]] = {}
    for u in U.nodes():
        z = z_score[u]
        p = p_coeff[u]
        if z >= 2.5:
            if p < 0.30:
                role = "Hub Provincial (R5)"
            elif p < 0.75:
                role = "Hub Conector (R6)"
            else:
                role = "Hub Global / Kinless (R7)"
        else:
            if p <= 0.05:
                role = "Ultra-Periférico (R1)"
            elif p <= 0.62:
                role = "Periférico (R2)"
            elif p <= 0.80:
                role = "Conector Não-Hub (R3)"
            else:
                role = "Kinless Não-Hub (R4)"
        roles[u] = (round(z, 4), round(p, 4), role)
    return roles


def permutation_assortativity_test(
    G: nx.Graph, attr_name: str, n_perm: int = PERM_RUNS, seed: int = RNG_SEED
) -> tuple[float, float, float, float]:
    """
    Calcula attribute_assortativity_coefficient e p-valor empírico bilateral
    contra n_perm permutações aleatórias dos rótulos dos nós.
    """
    r_emp = float(nx.attribute_assortativity_coefficient(G, attr_name))
    nodes = list(G.nodes())
    orig_vals = [G.nodes[u][attr_name] for u in nodes]
    rng = np.random.default_rng(seed)

    G_tmp = G.copy()
    null_vals = np.zeros(n_perm, dtype=float)
    for i in range(n_perm):
        perm = rng.permutation(orig_vals)
        nx.set_node_attributes(G_tmp, dict(zip(nodes, perm)), attr_name)
        val = nx.attribute_assortativity_coefficient(G_tmp, attr_name)
        null_vals[i] = float(val) if np.isfinite(val) else 0.0

    mu = float(null_vals.mean())
    sd = float(null_vals.std(ddof=1))
    z = (r_emp - mu) / sd if sd > 1e-12 else 0.0
    # p-valor empírico bilateral com correção +1/(n_perm+1)
    p_emp = float((np.sum(np.abs(null_vals - mu) >= abs(r_emp - mu)) + 1) / (n_perm + 1))
    return r_emp, mu, z, p_emp


# ---------------------------------------------------------------------------
# Visualizações (fig09, fig10, fig11)
# ---------------------------------------------------------------------------
def plot_composicao_e_cartografia(
    df_lwcc: pd.DataFrame, df_comm_sum: pd.DataFrame
) -> None:
    aplicar_estilo_cientifico()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 5.8), gridspec_kw={"width_ratios": [1.18, 1.0]}
    )

    # (a) Composição de domínios nas Top 8 comunidades Louvain
    top8 = df_comm_sum.head(8).iloc[::-1]
    dom_cols = ["system_utils", "data_science_ai", "cloud_devops", "dev_testing", "web_http", "other_unknown"]
    y = np.arange(len(top8))
    left = np.zeros(len(top8), dtype=float)

    for d_col in dom_cols:
        vals = top8[f"pct_dom_{d_col}"].to_numpy(dtype=float)
        ax1.barh(
            y,
            vals,
            left=left,
            color=DOMAIN_COLORS[d_col],
            alpha=0.88,
            label=DOMAIN_LABELS_PT[d_col],
            height=0.66,
        )
        for i, v in enumerate(vals):
            if v >= 14.0:
                ax1.text(
                    left[i] + v / 2.0,
                    i,
                    f"{v:.0f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=7.9,
                    fontweight="bold",
                )
        left += vals

    def short_comm_label(raw: str) -> str:
        s = raw.replace("opentelemetry-semantic-conventions", "otel-semconv").replace("googleapis-common-protos", "google-auth")
        return s[:30] + "…" if len(s) > 32 else s

    ylabels = [
        f"C{int(r['comm_id'])}: {short_comm_label(str(r['rotulo_curto']))}\n(n={int(r['n_nos'])}, CVE {r['pct_com_cve']:.0f}%)"
        for _, r in top8.iterrows()
    ]
    ax1.set_yticks(y)
    ax1.set_yticklabels(ylabels, fontsize=8.3)
    ax1.set_xlabel("Composição de domínios oficiais do PyPI (%)")
    ax1.set_title("(a) Composição Funcional das Top 8 Comunidades", fontsize=11.3)
    ax1.set_xlim(0, 100)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, fontsize=8.0)

    # (b) Cartografia de Guimerà & Amaral (P_i vs z_i)
    x_p = df_lwcc["participation_P"].to_numpy()
    y_z = df_lwcc["within_mod_z"].to_numpy()
    cves = df_lwcc["cve_count"].to_numpy()
    sizes = 20 + 18 * np.log1p(df_lwcc["upstream_dependents"].to_numpy())

    # Regiões cartográficas (Hubs: z >= 2.5; Conector: 0.30 <= P < 0.75; Global: P >= 0.75)
    ax2.axhline(2.5, color=PALETTE["slate"], linestyle="--", linewidth=1.1, alpha=0.75)
    ax2.axvline(0.30, color=PALETTE["slate"], linestyle=":", linewidth=0.95, alpha=0.65)
    ax2.axvline(0.75, color=PALETTE["slate"], linestyle=":", linewidth=0.95, alpha=0.65)

    mask_hub = y_z >= 2.5
    ax2.scatter(
        x_p[~mask_hub],
        y_z[~mask_hub],
        s=sizes[~mask_hub],
        color=PALETTE["gray"],
        alpha=0.35,
        edgecolors="none",
        label="Nós Não-Hub ($z_i < 2{,}5$)",
    )
    ax2.scatter(
        x_p[mask_hub & (cves == 0)],
        y_z[mask_hub & (cves == 0)],
        s=sizes[mask_hub & (cves == 0)] * 1.45,
        color=PALETTE["blue"],
        alpha=0.88,
        edgecolors="#0F172A",
        linewidths=0.6,
        label="Hubs sem CVE ($z_i \\geq 2{,}5$)",
        zorder=4,
    )
    ax2.scatter(
        x_p[mask_hub & (cves > 0)],
        y_z[mask_hub & (cves > 0)],
        s=sizes[mask_hub & (cves > 0)] * 1.55,
        color=PALETTE["red"],
        alpha=0.90,
        edgecolors="#0F172A",
        linewidths=0.65,
        label="Hubs com CVEs ($z_i \\geq 2{,}5$)",
        zorder=5,
    )

    # Etiquetas de regiões cartográficas
    y_top = max(y_z.max() * 1.24, 14.5)
    ax2.text(0.14, y_top * 0.96, "Hubs\nProvinciais", ha="center", va="top", fontsize=8.1, color=PALETTE["slate"], fontweight="bold")
    ax2.text(0.525, y_top * 0.96, "Hubs\nConectores", ha="center", va="top", fontsize=8.1, color=PALETTE["slate"], fontweight="bold")
    ax2.text(0.875, y_top * 0.96, "Hubs\nGlobais", ha="center", va="top", fontsize=8.1, color=PALETTE["crimson"], fontweight="bold")

    # Anota hubs mais emblemáticos (esparsos no espaço P_i vs z_i)
    hubs_df = df_lwcc[df_lwcc["within_mod_z"] >= 2.5].copy()
    # Pega top hubs por z_i e por P_i * upstream_dependents
    cand_z = hubs_df.sort_values("within_mod_z", ascending=False).head(8)["node_id"].tolist()
    cand_p = hubs_df.sort_values("participation_P", ascending=False).head(5)["node_id"].tolist()
    selected = list(dict.fromkeys(cand_z + cand_p))[:10]

    placed: list[tuple[float, float]] = []
    sub_h = hubs_df.set_index("node_id")
    for idx_s, pkg in enumerate(selected):
        if pkg not in sub_h.index:
            continue
        r = sub_h.loc[pkg]
        px, pz = float(r["participation_P"]), float(r["within_mod_z"])
        offsets = [
            (-12, 10, "right"),
            (12, 10, "left"),
            (-12, -12, "right"),
            (12, -12, "left"),
            (0, 15, "center"),
            (-16, 18, "right"),
            (16, -18, "left"),
        ]
        chosen = offsets[idx_s % len(offsets)]
        for dx, dy, ha in offsets:
            cx = px + dx * 0.008
            cz = pz + dy * 0.08
            if cx < 0.03 or cx > 0.97:
                continue
            if all(abs(cx - ox) > 0.17 or abs(cz - oz) > 1.15 for ox, oz in placed):
                chosen = (dx, dy, ha)
                placed.append((cx, cz))
                break
        else:
            placed.append((px + chosen[0] * 0.008, pz + chosen[1] * 0.08))

        dx, dy, ha = chosen
        ax2.annotate(
            pkg,
            xy=(px, pz),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=7.9,
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#CBD5E1", lw=0.55, alpha=0.90),
            arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.7),
            zorder=6,
        )

    ax2.set_xlabel(r"Coeficiente de Participação Inter-Módulos ($P_i$)")
    ax2.set_ylabel(r"Grau Intra-Módulo Padronizado ($z_i$)")
    ax2.set_title("(b) Cartografia Guimerà–Amaral: Pontes vs. Hubs Locais", fontsize=11.3)
    ax2.set_xlim(-0.03, 1.03)
    ax2.set_ylim(-1.8, y_top)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=8.0)

    fig.suptitle(
        "Eixo 3 — Organização Modular do PyPI e Papéis Estruturais Inter-Comunidades",
        fontsize=13.2,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22, wspace=0.26)
    png_p, pdf_p = salvar_figura(fig, "fig09_composicao_comunidades")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


def plot_forceatlas2_maps(
    U_core: nx.Graph,
    pos: dict[str, tuple[float, float]],
    df_lwcc: pd.DataFrame,
    df_comm_sum: pd.DataFrame,
) -> None:
    aplicar_estilo_cientifico()
    meta = df_lwcc.set_index("node_id")
    core_nodes = list(U_core.nodes())

    # Paleta distinta para Top 8 comunidades
    comm_palette = [
        "#2563EB",  # azul
        "#7C3AED",  # roxo
        "#0D9488",  # verde-água
        "#EA580C",  # laranja
        "#DC2626",  # vermelho
        "#0891B2",  # ciano
        "#CA8A04",  # mostarda
        "#DB2777",  # magenta
    ]
    top8_ids = df_comm_sum.head(8)["comm_id"].tolist()
    comm_to_color = {cid: comm_palette[i] for i, cid in enumerate(top8_ids)}
    comm_to_label = dict(zip(df_comm_sum["comm_id"], df_comm_sum["rotulo_curto"]))

    xs = np.array([pos[u][0] for u in core_nodes])
    ys = np.array([pos[u][1] for u in core_nodes])
    # Normaliza coordenadas para [-1, 1] para controle fino de rótulos
    xs = (xs - xs.mean()) / (xs.std() + 1e-9)
    ys = (ys - ys.mean()) / (ys.std() + 1e-9)
    pos_norm = {u: (float(x), float(y)) for u, x, y in zip(core_nodes, xs, ys)}

    up_vals = np.array([float(meta.loc[u, "upstream_dependents"]) for u in core_nodes])
    node_sizes = 18.0 + 36.0 * np.power(np.log1p(up_vals), 1.45)

    # Seleciona top hubs (2 por comunidade principal + top globais) para rotulagem sem sobreposição
    label_cands = []
    for cid in top8_ids:
        sub_c = meta[(meta.index.isin(core_nodes)) & (meta["comm_id"] == cid)]
        label_cands.extend(sub_c.sort_values("upstream_dependents", ascending=False).head(2).index.tolist())
    label_cands.extend(
        meta[meta.index.isin(core_nodes)].sort_values("upstream_dependents", ascending=False).head(10).index.tolist()
    )
    label_cands = list(dict.fromkeys(label_cands))

    def draw_non_overlapping_labels(ax: plt.Axes, candidates: list[str], max_labels: int = 18) -> None:
        placed_xy: list[tuple[float, float]] = []
        drawn = 0
        # Ordena por importância (alcance transitivo)
        cands_sorted = sorted(candidates, key=lambda u: float(meta.loc[u, "upstream_dependents"]), reverse=True)
        for u in cands_sorted:
            if drawn >= max_labels:
                break
            x0, y0 = pos_norm[u]
            if any(abs(x0 - px) < 0.42 and abs(y0 - py) < 0.22 for px, py in placed_xy):
                continue
            placed_xy.append((x0, y0))
            drawn += 1
            ax.annotate(
                u,
                xy=(x0, y0),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.9,
                fontweight="bold",
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="#CBD5E1", lw=0.5, alpha=0.88),
                zorder=8,
            )

    # --- FIG 10: Mapa ForceAtlas2 colorido por Comunidade Louvain ---
    fig, ax = plt.subplots(figsize=(12.0, 8.2))
    ax.set_facecolor("#FAFCFF")
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Desenha arestas sutis
    for u, v in U_core.edges():
        x0, y0 = pos_norm[u]
        x1, y1 = pos_norm[v]
        same_c = meta.loc[u, "comm_id"] == meta.loc[v, "comm_id"]
        ec = comm_to_color.get(int(meta.loc[u, "comm_id"]), "#CBD5E1") if same_c else "#CBD5E1"
        ax.plot([x0, x1], [y0, y1], color=ec, alpha=0.14 if same_c else 0.06, linewidth=0.55, zorder=1)

    colors_c = [comm_to_color.get(int(meta.loc[u, "comm_id"]), "#94A3B8") for u in core_nodes]
    ax.scatter(
        [pos_norm[u][0] for u in core_nodes],
        [pos_norm[u][1] for u in core_nodes],
        s=node_sizes,
        c=colors_c,
        alpha=0.88,
        edgecolors="white",
        linewidths=0.55,
        zorder=4,
    )

    draw_non_overlapping_labels(ax, label_cands, max_labels=18)

    handles = [
        mpatches.Patch(color=comm_to_color[cid], label=f"C{cid}: {comm_to_label[cid]}")
        for cid in top8_ids
    ]
    handles.append(mpatches.Patch(color="#94A3B8", label="Outras comunidades menores"))
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=3,
        fontsize=8.3,
        frameon=True,
    )
    ax.set_title(
        f"Mapa Topológico do Núcleo do PyPI (ForceAtlas2, $k$-core $\\geq 4$, $n={U_core.number_of_nodes()}$ nós) — Comunidades Louvain",
        fontsize=12.4,
        fontweight="bold",
        pad=10,
    )
    fig.tight_layout()
    p10_png, p10_pdf = salvar_figura(fig, "fig10_rede_forceatlas2_comunidades")
    print(f"    [+] Figura salva: {p10_png} e {p10_pdf}")

    # --- FIG 11: Mesmo Layout ForceAtlas2 colorido por Risco Sistêmico & CVEs ---
    fig, ax = plt.subplots(figsize=(12.0, 8.2))
    ax.set_facecolor("#FAFCFF")
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    for u, v in U_core.edges():
        x0, y0 = pos_norm[u]
        x1, y1 = pos_norm[v]
        ax.plot([x0, x1], [y0, y1], color="#CBD5E1", alpha=0.10, linewidth=0.5, zorder=1)

    # Classificação em 4 camadas de risco/exposição
    tier_colors = []
    tier_z = []
    for u in core_nodes:
        cve_n = int(meta.loc[u, "cve_count"])
        up_n = int(meta.loc[u, "upstream_dependents"])
        if cve_n > 0 and up_n >= 40:
            tier_colors.append(PALETTE["crimson"])
            tier_z.append(6)
        elif cve_n > 0:
            tier_colors.append(PALETTE["orange"])
            tier_z.append(5)
        elif up_n >= 40:
            tier_colors.append(PALETTE["navy"])
            tier_z.append(4)
        else:
            tier_colors.append("#CBD5E1")
            tier_z.append(3)

    # Desenha em camadas de z-order para destacar nós críticos acima dos neutros
    for z_lvl in (3, 4, 5, 6):
        idxs = [i for i, z in enumerate(tier_z) if z == z_lvl]
        if not idxs:
            continue
        ax.scatter(
            [pos_norm[core_nodes[i]][0] for i in idxs],
            [pos_norm[core_nodes[i]][1] for i in idxs],
            s=[node_sizes[i] for i in idxs],
            c=[tier_colors[i] for i in idxs],
            alpha=0.92 if z_lvl >= 4 else 0.55,
            edgecolors="white" if z_lvl < 6 else "#0F172A",
            linewidths=0.8 if z_lvl == 6 else 0.45,
            zorder=z_lvl,
        )

    risk_cands = (
        meta[meta.index.isin(core_nodes)]
        .sort_values("systemic_risk_index", ascending=False)
        .head(14)
        .index.tolist()
        + ["typing-extensions", "packaging", "pycparser", "cffi"]
    )
    risk_cands = [u for u in dict.fromkeys(risk_cands) if u in pos_norm]
    draw_non_overlapping_labels(ax, risk_cands, max_labels=16)

    risk_handles = [
        mpatches.Patch(color=PALETTE["crimson"], label="Hub Crítico c/ CVEs (alcance $\\geq 40$ + OSV.dev)"),
        mpatches.Patch(color=PALETTE["orange"], label="Pacote c/ histórico de CVEs (alcance $< 40$)"),
        mpatches.Patch(color=PALETTE["navy"], label="Hub Estrutural sem CVEs (alcance $\\geq 40$)"),
        mpatches.Patch(color="#CBD5E1", label="Demais pacotes do núcleo ($k \\geq 4$)"),
    ]
    ax.legend(
        handles=risk_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=2,
        fontsize=8.5,
        frameon=True,
    )
    ax.set_title(
        f"Mapa de Risco e Exposição no Núcleo do PyPI (ForceAtlas2, $k$-core $\\geq 4$, $n={U_core.number_of_nodes()}$ nós)",
        fontsize=12.4,
        fontweight="bold",
        pad=10,
    )
    fig.tight_layout()
    p11_png, p11_pdf = salvar_figura(fig, "fig11_rede_forceatlas2_risco")
    print(f"    [+] Figura salva: {p11_png} e {p11_pdf}")


# ---------------------------------------------------------------------------
# Execução Principal
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 5 — EIXO 3: COMUNIDADES, ALINHAMENTO FUNCIONAL, HOMOFILIA E FORCEATLAS2")
    print("=" * 78)

    G_full = nx.read_graphml(DATA_DIR / "rede_pypi.graphml")
    df_edges = pd.read_csv(DATA_DIR / "arestas.csv")
    df_cent = pd.read_csv(TAB_DIR / "nos_centralidades.csv")

    G_mand = nx.DiGraph()
    G_mand.add_nodes_from(G_full.nodes(data=True))
    G_mand.add_edges_from(
        (u, v, d) for u, v, d in G_full.edges(data=True) if d.get("is_mandatory")
    )

    U_mand = G_mand.to_undirected()
    U_mand.remove_edges_from(nx.selfloop_edges(U_mand))
    lwcc_nodes = max(nx.connected_components(U_mand), key=len)
    U_lwcc = U_mand.subgraph(lwcc_nodes).copy()
    print(f"[*] LWCC não-direcionado de G_mand: {U_lwcc.number_of_nodes()} nós, {U_lwcc.number_of_edges()} arestas.")

    # 1. Detecção de Comunidades + Modelo Nulo (COMM-01)
    print("[*] 1. Executando Louvain (res=0.8, 1.0, 1.2), Greedy Modularity e Label Propagation...")
    alg_rows = []
    partitions: dict[str, list[set[str]]] = {}

    for res in (0.8, 1.0, 1.2):
        comms = list(nx.community.louvain_communities(U_lwcc, resolution=res, seed=RNG_SEED))
        comms = sorted(comms, key=len, reverse=True)
        q_val = float(nx.community.modularity(U_lwcc, comms))
        key = f"Louvain (res={res})"
        partitions[key] = comms
        alg_rows.append(
            {
                "algoritmo": key,
                "n_comunidades": len(comms),
                "maior_comunidade": len(comms[0]),
                "modularidade_Q": round(q_val, 4),
            }
        )

    comms_greedy = sorted(
        list(nx.community.greedy_modularity_communities(U_lwcc)), key=len, reverse=True
    )
    q_greedy = float(nx.community.modularity(U_lwcc, comms_greedy))
    partitions["Greedy Modularity"] = comms_greedy
    alg_rows.append(
        {
            "algoritmo": "Greedy Modularity",
            "n_comunidades": len(comms_greedy),
            "maior_comunidade": len(comms_greedy[0]),
            "modularidade_Q": round(q_greedy, 4),
        }
    )

    comms_lpa = sorted(
        list(nx.community.asyn_lpa_communities(U_lwcc, seed=RNG_SEED)), key=len, reverse=True
    )
    q_lpa = float(nx.community.modularity(U_lwcc, comms_lpa))
    partitions["Label Propagation"] = comms_lpa
    alg_rows.append(
        {
            "algoritmo": "Label Propagation",
            "n_comunidades": len(comms_lpa),
            "maior_comunidade": len(comms_lpa[0]),
            "modularidade_Q": round(q_lpa, 4),
        }
    )

    # Modelo nulo Configuration Model (double_edge_swap preservando graus) para Modularidade Q
    print(f"[*]    Calculando modularidade nula ({NULL_COMM_RUNS} realizações Configuration Model)...")
    q_nulls = []
    for i in range(NULL_COMM_RUNS):
        U_null = U_lwcc.copy()
        nx.double_edge_swap(U_null, nswap=5 * U_lwcc.number_of_edges(), max_tries=50 * U_lwcc.number_of_edges(), seed=RNG_SEED + i)
        c_null = list(nx.community.louvain_communities(U_null, resolution=1.0, seed=RNG_SEED + i))
        q_nulls.append(float(nx.community.modularity(U_null, c_null)))
    q_null_mean = float(np.mean(q_nulls))
    q_null_std = float(np.std(q_nulls, ddof=1))

    # Partição canônica: Louvain res=1.0
    main_comms = partitions["Louvain (res=1.0)"]
    comm_of: dict[str, int] = {}
    for cid, cset in enumerate(main_comms, start=1):
        for u in cset:
            comm_of[u] = cid

    # 2. Alinhamento Funcional NMI / ARI vs. Domínios Oficiais do PyPI (COMM-02)
    print("[*] 2. Validando alinhamento funcional (NMI / ARI com teste de permutação)...")
    df_lwcc = df_cent[df_cent["node_id"].isin(lwcc_nodes)].copy()
    df_lwcc["comm_id"] = df_lwcc["node_id"].map(comm_of)

    # Adiciona NMI e ARI de cada algoritmo contra domínios conhecidos
    known_df = df_lwcc[df_lwcc["domain"] != "other_unknown"].copy()
    known_nodes = known_df["node_id"].tolist()
    known_domains = known_df["domain"].tolist()

    for row in alg_rows:
        p_map = {}
        for cid, cset in enumerate(partitions[row["algoritmo"]], start=1):
            for u in cset:
                p_map[u] = cid
        pred_labels = [p_map[u] for u in known_nodes]
        nmi, ari = compute_nmi_ari(pred_labels, known_domains)
        row["NMI_vs_dominios"] = round(nmi, 4)
        row["ARI_vs_dominios"] = round(ari, 4)
        row["Q_null_media"] = round(q_null_mean, 4)
        row["Q_null_dp"] = round(q_null_std, 4)
        row["z_score_Q"] = round((row["modularidade_Q"] - q_null_mean) / q_null_std, 2) if q_null_std > 0 else 0.0

    df_algs = pd.DataFrame(alg_rows)
    df_algs.to_csv(TAB_DIR / "comunidades_algoritmos.csv", index=False)

    # Teste de permutação para NMI do Louvain (res=1.0)
    louvain_known = [comm_of[u] for u in known_nodes]
    nmi_emp, ari_emp = compute_nmi_ari(louvain_known, known_domains)
    rng = np.random.default_rng(RNG_SEED)
    nmi_null = np.array([compute_nmi_ari(louvain_known, rng.permutation(known_domains).tolist())[0] for _ in range(PERM_RUNS)])
    nmi_z = (nmi_emp - nmi_null.mean()) / (nmi_null.std(ddof=1) + 1e-12)
    nmi_p = (np.sum(nmi_null >= nmi_emp) + 1) / (PERM_RUNS + 1)
    print(f"    [+] Louvain (res=1.0): Q={df_algs.loc[1,'modularidade_Q']:.4f} vs. Null={q_null_mean:.4f}±{q_null_std:.4f} (z={df_algs.loc[1,'z_score_Q']:+.1f})")
    print(f"    [+] Alinhamento com domínios: NMI={nmi_emp:.4f} (Null={nmi_null.mean():.4f}, z={nmi_z:+.1f}, p={nmi_p:.4f}), ARI={ari_emp:.4f}")

    # Cartografia de Guimerà & Amaral
    roles = guimera_amaral_roles(U_lwcc, comm_of)
    df_lwcc["within_mod_z"] = df_lwcc["node_id"].map(lambda u: roles[u][0])
    df_lwcc["participation_P"] = df_lwcc["node_id"].map(lambda u: roles[u][1])
    df_lwcc["guimera_role"] = df_lwcc["node_id"].map(lambda u: roles[u][2])
    df_lwcc.to_csv(TAB_DIR / "nos_comunidades_cartografia.csv", index=False)

    # Resumo detalhado das comunidades Louvain
    df_em = df_edges[df_edges["is_mandatory"]].copy()
    dom_cols = ["system_utils", "data_science_ai", "cloud_devops", "dev_testing", "web_http", "other_unknown"]
    comm_sum_rows = []
    for cid in range(1, len(main_comms) + 1):
        grp = df_lwcc[df_lwcc["comm_id"] == cid]
        n_c = len(grp)
        top_pkgs = grp.sort_values(["upstream_dependents", "in_degree"], ascending=False)["node_id"].head(5).tolist()
        dom_counts = grp["domain"].value_counts()
        # Domínio predominante entre os classificados
        dom_known = grp[grp["domain"] != "other_unknown"]["domain"].value_counts()
        dom_pred = dom_known.index[0] if len(dom_known) > 0 else "other_unknown"
        purity = 100.0 * dom_known.iloc[0] / dom_known.sum() if len(dom_known) > 0 else 0.0

        # Arestas obrigatórias saindo desta comunidade
        e_sub = df_em[df_em["source"].isin(set(grp["node_id"]))]
        pct_unp = 100.0 * float((e_sub["coupling_regime"] == "unpinned").mean()) if len(e_sub) > 0 else 0.0
        pct_cap = 100.0 * float((e_sub["coupling_regime"] == "capped").mean()) if len(e_sub) > 0 else 0.0
        pct_pin = 100.0 * float((e_sub["coupling_regime"] == "pinned").mean()) if len(e_sub) > 0 else 0.0

        # Rótulo curto interpretável a partir dos 2 principais hubs
        rotulo = f"{top_pkgs[0]} / {top_pkgs[1]}" if len(top_pkgs) >= 2 else top_pkgs[0]

        row_c: dict[str, Any] = {
            "comm_id": cid,
            "rotulo_curto": rotulo,
            "n_nos": n_c,
            "pct_lwcc": round(100.0 * n_c / len(df_lwcc), 2),
            "dominio_predominante": dom_pred,
            "pureza_dominio_pct": round(purity, 1),
            "pct_com_cve": round(100.0 * float(grp["has_cve"].mean()), 1),
            "total_cves": int(grp["cve_count"].sum()),
            "pct_arestas_unpinned": round(pct_unp, 1),
            "pct_arestas_capped": round(pct_cap, 1),
            "pct_arestas_pinned": round(pct_pin, 1),
            "top5_pacotes": ", ".join(top_pkgs),
        }
        for d_col in dom_cols:
            row_c[f"pct_dom_{d_col}"] = round(100.0 * float(dom_counts.get(d_col, 0)) / n_c, 1)
        comm_sum_rows.append(row_c)

    df_comm_sum = pd.DataFrame(comm_sum_rows)
    df_comm_sum.to_csv(TAB_DIR / "comunidades_resumo.csv", index=False)

    # 3. Homofilia e Assortatividade com Testes de Permutação (COMM-03)
    print(f"[*] 3. Calculando assortatividade e homofilia ({PERM_RUNS} permutações para p-valor)...")
    hom_rows = []

    # Assortatividade de grau (4 pares direcionados + não-direcionado)
    for lbl, r_val in [
        ("Grau (não-direcionado)", float(nx.degree_pearson_correlation_coefficient(U_mand))),
        ("Grau direcionado (out -> in)", float(nx.degree_pearson_correlation_coefficient(G_mand, x="out", y="in"))),
        ("Grau direcionado (in -> in)", float(nx.degree_pearson_correlation_coefficient(G_mand, x="in", y="in"))),
        ("Grau direcionado (out -> out)", float(nx.degree_pearson_correlation_coefficient(G_mand, x="out", y="out"))),
        ("Grau direcionado (in -> out)", float(nx.degree_pearson_correlation_coefficient(G_mand, x="in", y="out"))),
    ]:
        hom_rows.append(
            {
                "atributo_ou_metrica": lbl,
                "escopo": "G_mand (completo)",
                "coeficiente_r": round(r_val, 4),
                "null_media": np.nan,
                "z_score": np.nan,
                "p_valor_emp": np.nan,
            }
        )

    # Homofilia de Domínio (apenas nós com domínio conhecido)
    dom_nodes = [u for u, d in G_mand.nodes(data=True) if d.get("domain") != "other_unknown"]
    G_dom = G_mand.subgraph(dom_nodes).copy()
    r_d, mu_d, z_d, p_d = permutation_assortativity_test(G_dom, "domain")
    hom_rows.append(
        {
            "atributo_ou_metrica": "Homofilia de Domínio (Topic PyPI)",
            "escopo": f"G_mand classificados (n={len(dom_nodes)})",
            "coeficiente_r": round(r_d, 4),
            "null_media": round(mu_d, 4),
            "z_score": round(z_d, 2),
            "p_valor_emp": round(p_d, 4),
        }
    )

    # Homofilia de Licença (permissive vs copyleft)
    lic_nodes = [u for u, d in G_mand.nodes(data=True) if d.get("license_group") in ("permissive", "copyleft")]
    G_lic = G_mand.subgraph(lic_nodes).copy()
    r_l, mu_l, z_l, p_l = permutation_assortativity_test(G_lic, "license_group")
    hom_rows.append(
        {
            "atributo_ou_metrica": "Homofilia de Licença (Permissiva vs Copyleft)",
            "escopo": f"G_mand licenças conhecidas (n={len(lic_nodes)})",
            "coeficiente_r": round(r_l, 4),
            "null_media": round(mu_l, 4),
            "z_score": round(z_l, 2),
            "p_valor_emp": round(p_l, 4),
        }
    )

    # Homofilia de Vulnerabilidade (has_cve)
    r_c, mu_c, z_c, p_c = permutation_assortativity_test(G_mand, "has_cve")
    hom_rows.append(
        {
            "atributo_ou_metrica": "Homofilia de Vulnerabilidade (has_cve)",
            "escopo": "G_mand (completo)",
            "coeficiente_r": round(r_c, 4),
            "null_media": round(mu_c, 4),
            "z_score": round(z_c, 2),
            "p_valor_emp": round(p_c, 4),
        }
    )

    # Homofilia de Comunidade (referência)
    df_hom = pd.DataFrame(hom_rows)
    df_hom.to_csv(TAB_DIR / "homofilia_assortatividade.csv", index=False)

    # Matriz de mistura direcionada de licenças (source -> target: quem depende de copyleft?)
    lic_map = dict(zip(df_cent["node_id"], df_cent["license_group"]))
    mix_counts = Counter(
        (lic_map[u], lic_map[v]) for u, v in G_mand.edges()
    )
    lic_groups = ["permissive", "copyleft", "other_unknown"]
    mix_rows = []
    tot_e = G_mand.number_of_edges()
    for src_g in lic_groups:
        row_tot = sum(mix_counts[(src_g, tg)] for tg in lic_groups)
        for tg in lic_groups:
            cnt = mix_counts[(src_g, tg)]
            mix_rows.append(
                {
                    "origem_dependente": src_g,
                    "destino_dependencia": tg,
                    "n_arestas": cnt,
                    "pct_total_arestas": round(100.0 * cnt / tot_e, 2),
                    "pct_dentro_origem": round(100.0 * cnt / row_tot, 2) if row_tot > 0 else 0.0,
                }
            )
    df_mix = pd.DataFrame(mix_rows)
    df_mix.to_csv(TAB_DIR / "matriz_mistura_licencas.csv", index=False)

    # 4. Visualização 1: Composição + Cartografia Guimerà-Amaral (fig09)
    print("[*] 4. Gerando fig09 (composição funcional + cartografia Guimerà-Amaral)...")
    plot_composicao_e_cartografia(df_lwcc, df_comm_sum)

    # 5. Layout ForceAtlas2 no núcleo k-core >= 4 (COMM-03 -> fig10 e fig11)
    core4_nodes = df_lwcc[df_lwcc["k_core"] >= 4]["node_id"].tolist()
    U_core_raw = U_lwcc.subgraph(core4_nodes).copy()
    core_lcc = max(nx.connected_components(U_core_raw), key=len)
    U_core = U_core_raw.subgraph(core_lcc).copy()
    print(f"[*] 5. Calculando layout ForceAtlas2 para o núcleo k-core >= 4 ({U_core.number_of_nodes()} nós, {U_core.number_of_edges()} arestas)...")

    init_pos = nx.spring_layout(U_core, seed=RNG_SEED)
    fa2 = ForceAtlas2(
        outboundAttractionDistribution=True,
        linLogMode=False,
        edgeWeightInfluence=1.0,
        jitterTolerance=1.0,
        barnesHutOptimize=True,
        barnesHutTheta=1.2,
        scalingRatio=5.0,
        strongGravityMode=False,
        gravity=1.2,
        verbose=False,
    )
    pos_fa2 = fa2.forceatlas2_networkx_layout(U_core, pos=init_pos, iterations=1200)
    plot_forceatlas2_maps(U_core, pos_fa2, df_lwcc, df_comm_sum)

    # Relatório resumido no console
    print("\n" + "=" * 78)
    print("ALGORITMOS DE DETECÇÃO DE COMUNIDADES (LWCC DE G_mand)")
    print("=" * 78)
    print(df_algs.to_string(index=False))

    print("\n" + "=" * 78)
    print("TOP 10 COMUNIDADES LOUVAIN (res=1.0)")
    print("=" * 78)
    print(
        df_comm_sum[
            ["comm_id", "n_nos", "pct_lwcc", "dominio_predominante", "pureza_dominio_pct", "pct_com_cve", "pct_arestas_unpinned", "top5_pacotes"]
        ]
        .head(10)
        .to_string(index=False)
    )

    print("\n" + "=" * 78)
    print("TOP 12 HUBS NA CARTOGRAFIA DE GUIMERÀ–AMARAL (z_i >= 2.5)")
    print("=" * 78)
    print(
        df_lwcc[df_lwcc["within_mod_z"] >= 2.5]
        .sort_values("within_mod_z", ascending=False)[
            ["node_id", "comm_id", "within_mod_z", "participation_P", "guimera_role", "upstream_dependents", "cve_count"]
        ]
        .head(12)
        .to_string(index=False)
    )

    print("\n" + "=" * 78)
    print("HOMOFILIA E ASSORTATIVIDADE (G_mand)")
    print("=" * 78)
    print(df_hom.to_string(index=False))

    print("\n" + "=" * 78)
    print("MATRIZ DE MISTURA DE LICENÇAS (source -> target em G_mand)")
    print("=" * 78)
    print(df_mix.to_string(index=False))

    print(f"\n[✔] Fase 5 executada em {time.time() - t0:.2f} s.")


if __name__ == "__main__":
    main()
