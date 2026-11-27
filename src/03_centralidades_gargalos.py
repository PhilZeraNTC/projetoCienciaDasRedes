#!/usr/bin/env python3
"""
Fase 3 — Eixo 1: Gargalos Estruturais, Centralidades Direcionadas, k-Cores e Efeito xkcd 2347.

Requisitos cobertos: CENT-01, CENT-02, CENT-03
Entradas:
  - projetoFinal/dados/rede_pypi.graphml
  - projetoFinal/dados/nos.csv
Saídas:
  - projetoFinal/tabelas/nos_centralidades.csv
  - projetoFinal/tabelas/top15_centralidades.csv
  - projetoFinal/tabelas/kcore_resumo.csv
  - projetoFinal/tabelas/correlacoes_spearman.csv
  - projetoFinal/tabelas/correlacoes_spearman_pvals.csv
  - projetoFinal/tabelas/dependencias_ocultas_xkcd2347.csv
  - projetoFinal/figuras/fig02_top_centralidades.png (.pdf)
  - projetoFinal/figuras/fig03_mapa_risco_xkcd2347.png (.pdf)
"""

from __future__ import annotations

import time
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

from estilo_figuras import (
    PALETTE,
    ROOT_DIR,
    TAB_DIR,
    aplicar_estilo_cientifico,
    salvar_figura,
)

DATA_DIR = ROOT_DIR / "dados"


def norm_log1p(series: pd.Series) -> np.ndarray:
    arr = np.maximum(series.to_numpy(dtype=float), 0.0)
    vals = np.log1p(arr)
    mx = vals.max()
    return vals / mx if mx > 0 else np.zeros_like(vals)


# ---------------------------------------------------------------------------
# Visualização 1: Painel 2x2 de Centralidades & k-Cores
# ---------------------------------------------------------------------------
def plot_top_centralidades(df: pd.DataFrame, df_kcore: pd.DataFrame) -> None:
    aplicar_estilo_cientifico()
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.6))

    # (a) Top 12 Alcance Transitivo empilhado (Direto vs Indireto)
    ax = axes[0, 0]
    top_up = df.sort_values("upstream_dependents", ascending=False).head(12).iloc[::-1]
    y = np.arange(len(top_up))
    direct = top_up["in_degree"].to_numpy()
    indirect = top_up["indirect_dependents"].to_numpy()
    ax.barh(y, direct, color=PALETTE["blue"], label=r"Dependentes diretos ($k_{\mathrm{in}}$)")
    ax.barh(y, indirect, left=direct, color=PALETTE["cyan"], alpha=0.82, label=r"Dependentes indiretos ($h \geq 2$)")
    ax.set_yticks(y)
    ax.set_yticklabels(top_up["node_id"])
    ax.set_xlabel("Total de pacotes dependentes (alcance transitivo)")
    ax.set_title("(a) Top 12 Alcance Transitivo: Direto vs. Oculto (Indireto)")
    ax.legend(loc="lower right", fontsize=8.5)
    for i, (d, ind, pct) in enumerate(zip(direct, indirect, top_up["upstream_pct"])):
        ax.text(d + ind + 6, i, f"{int(d+ind)} ({pct:.1f}%)", va="center", fontsize=8.2, color="#1E293B")
    ax.set_xlim(0, (direct + indirect).max() * 1.24)

    # (b) Top 12 PageRank Direcionado
    ax = axes[0, 1]
    top_pr = df.sort_values("pagerank", ascending=False).head(12).iloc[::-1]
    y = np.arange(len(top_pr))
    colors_pr = [PALETTE["red"] if c > 0 else PALETTE["navy"] for c in top_pr["cve_count"]]
    ax.barh(y, top_pr["pagerank"], color=colors_pr, alpha=0.88)
    ax.set_yticks(y)
    ax.set_yticklabels(top_pr["node_id"])
    ax.set_xlabel("PageRank Direcionado ($\\alpha = 0{,}85$)")
    ax.set_title("(b) Top 12 PageRank (Vermelho = possui CVEs no OSV.dev)")
    for i, (pr_v, cve_n) in enumerate(zip(top_pr["pagerank"], top_pr["cve_count"])):
        cve_lbl = "1 CVE" if int(cve_n) == 1 else f"{int(cve_n)} CVEs"
        tag = f"{pr_v:.4f} ({cve_lbl})" if cve_n > 0 else f"{pr_v:.4f}"
        ax.text(pr_v + top_pr["pagerank"].max() * 0.015, i, tag, va="center", fontsize=8.0, color="#1E293B")
    ax.set_xlim(0, top_pr["pagerank"].max() * 1.32)

    # (c) Top 12 Betweenness Centrality Direcionada (Pontes)
    ax = axes[1, 0]
    top_bw = df.sort_values("betweenness", ascending=False).head(12).iloc[::-1]
    y = np.arange(len(top_bw))
    bw_scaled = top_bw["betweenness"] * 1e4
    colors_bw = [PALETTE["orange"] if c > 0 else PALETTE["purple"] for c in top_bw["cve_count"]]
    ax.barh(y, bw_scaled, color=colors_bw, alpha=0.88)
    ax.set_yticks(y)
    ax.set_yticklabels(top_bw["node_id"])
    ax.set_xlabel(r"Betweenness Centrality Direcionada ($\times 10^{-4}$)")
    ax.set_title("(c) Top 12 Bibliotecas-Ponte (Laranja = possui CVEs)")
    for i, (bw_v, cve_n) in enumerate(zip(bw_scaled, top_bw["cve_count"])):
        cve_lbl = "1 CVE" if int(cve_n) == 1 else f"{int(cve_n)} CVEs"
        tag = f"{bw_v:.2f} ({cve_lbl})" if cve_n > 0 else f"{bw_v:.2f}"
        ax.text(bw_v + bw_scaled.max() * 0.018, i, tag, va="center", fontsize=8.0, color="#1E293B")
    ax.set_xlim(0, bw_scaled.max() * 1.38)

    # (d) Decomposição k-Core: contagem de nós e concentração de CVEs por casca
    ax = axes[1, 1]
    ks = df_kcore["k_core"].to_numpy()
    counts = df_kcore["n_nos"].to_numpy()
    cve_pct = df_kcore["pct_nos_com_cve"].to_numpy()

    bars = ax.bar(ks, counts, color=PALETTE["slate"], alpha=0.72, width=0.65, label="Número de pacotes na casca $k$")
    ax.set_xlabel("Número do $k$-Core (casca topológica)")
    ax.set_ylabel("Número de pacotes", color=PALETTE["slate"])
    ax.set_xticks(ks)
    ax.set_title("(d) Estrutura Núcleo–Periferia ($k$-Core) vs. Exposição a CVEs")

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(PALETTE["red"])
    ax2.grid(False)
    ax2.plot(
        ks,
        cve_pct,
        "o-",
        color=PALETTE["red"],
        linewidth=2.2,
        markersize=6.5,
        label="% de pacotes com CVEs",
    )
    ax2.set_ylabel("% de pacotes com CVEs no OSV.dev", color=PALETTE["red"])
    ax2.tick_params(axis="y", colors=PALETTE["red"])
    ax2.set_ylim(0, max(cve_pct.max() * 1.22, 45))

    for k_val, pct_val in zip(ks, cve_pct):
        ax2.annotate(
            f"{pct_val:.0f}%",
            xy=(k_val, pct_val),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            fontsize=8.2,
            color=PALETTE["crimson"],
            fontweight="bold",
        )

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8.3)

    fig.suptitle(
        "Eixo 1 — Hierarquia de Centralidades, Bibliotecas-Ponte e Núcleo–Periferia ($G_{\\mathrm{mand}}$)",
        fontsize=13.5,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig02_top_centralidades")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


# ---------------------------------------------------------------------------
# Visualização 2: Mapa de Risco Sistêmico (Efeito xkcd 2347)
# ---------------------------------------------------------------------------
def plot_mapa_risco_xkcd(df: pd.DataFrame) -> None:
    aplicar_estilo_cientifico()
    fig, ax = plt.subplots(figsize=(11.2, 6.4))

    sub = df[(df["upstream_dependents"] >= 1) & (df["downloads_30d"] > 0)].copy()
    x = sub["downloads_30d"].to_numpy(dtype=float)
    y = sub["upstream_dependents"].to_numpy(dtype=float)
    cves = sub["cve_count"].to_numpy(dtype=float)
    sizes = 24 + 4200 * sub["pagerank"].to_numpy(dtype=float)

    # Separa nós sem CVE (fundo neutro) e nós com CVE (colormap quente em log)
    mask_no_cve = cves == 0
    mask_cve = cves > 0

    ax.scatter(
        x[mask_no_cve],
        y[mask_no_cve],
        s=sizes[mask_no_cve],
        color=PALETTE["gray"],
        alpha=0.42,
        edgecolors="white",
        linewidths=0.35,
        label="Sem CVEs registradas no OSV.dev",
        zorder=2,
    )

    sc = ax.scatter(
        x[mask_cve],
        y[mask_cve],
        s=sizes[mask_cve],
        c=np.log10(cves[mask_cve] + 1.0),
        cmap="YlOrRd",
        vmin=0.25,
        vmax=np.log10(cves.max() + 1.0),
        alpha=0.88,
        edgecolors="#1E293B",
        linewidths=0.55,
        label="Com histórico de CVEs (cor = intensidade)",
        zorder=4,
    )

    cbar = fig.colorbar(sc, ax=ax, pad=0.02, aspect=28)
    tick_vals = [1, 3, 10, 30, 100, 300]
    cbar.set_ticks([np.log10(v + 1) for v in tick_vals if v <= cves.max() + 20])
    cbar.set_ticklabels([str(v) for v in tick_vals if v <= cves.max() + 20])
    cbar.set_label("Número de CVEs únicas (OSV.dev)", fontsize=10)

    ax.set_xscale("log")
    ax.set_yscale("log")

    # Quadrante de alto alcance transitivo (linha de referência P95)
    p95_up = float(np.percentile(y, 95))
    med_dl = float(np.median(x))
    ax.axhline(p95_up, color=PALETTE["red"], linestyle="--", linewidth=1.1, alpha=0.65)
    ax.axvline(med_dl, color=PALETTE["slate"], linestyle=":", linewidth=1.0, alpha=0.55)
    ax.text(
        1.2e5,
        p95_up * 0.80,
        f"Top 5% Alcance Transitivo ($\\geq {int(p95_up)}$ dependentes)",
        fontsize=8.6,
        color=PALETTE["crimson"],
        fontweight="bold",
    )

    # Nós-chave cuidadosamente posicionados em escada limpa (zero sobreposição)
    manual_labels = {
        "typing-extensions": (-24, 18, "right"),
        "idna": (-32, 24, "right"),
        "certifi": (-34, 8, "right"),
        "urllib3": (-42, -8, "right"),
        "pycparser": (-42, -16, "right"),
        "cryptography": (-42, -24, "right"),
        "httpx2-jsfetch": (14, 14, "left"),
        "aiohttp": (-28, 14, "right"),
        "pyjwt": (-30, -10, "right"),
        "pillow": (-28, -20, "right"),
        "django": (-18, 12, "right"),
    }

    sub_idx = sub.set_index("node_id")
    for pkg, (dx, dy, ha) in manual_labels.items():
        if pkg not in sub_idx.index:
            continue
        row = sub_idx.loc[pkg]
        cve_int = int(row["cve_count"])
        cve_txt = f"; {cve_int} CVE" if cve_int == 1 else (f"; {cve_int} CVEs" if cve_int > 1 else "")
        extra_tag = "; k_in=1" if pkg == "pycparser" else ""
        lbl = f"{pkg} ({int(row['upstream_dependents'])}{extra_tag}{cve_txt})"
        ax.annotate(
            lbl,
            xy=(row["downloads_30d"], row["upstream_dependents"]),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=8.1,
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#CBD5E1", lw=0.6, alpha=0.92),
            arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.75, connectionstyle="arc3,rad=0.06"),
            zorder=6,
        )

    ax.set_xlabel("Downloads mensais no PyPI (BigQuery — escala log)")
    ax.set_ylabel("Alcance Transitivo — pacotes dependentes em $G_{\\mathrm{mand}}$ (escala log)")
    ax.set_title(
        "Mapa de Risco Sistêmico (Efeito xkcd 2347): Popularidade, Alcance Transitivo e CVEs",
        pad=12,
    )
    ax.set_ylim(0.75, y.max() * 2.4)
    ax.set_xlim(x.min() * 0.65, x.max() * 2.8)
    ax.legend(loc="lower left", frameon=True, fontsize=8.8)

    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig03_mapa_risco_xkcd2347")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


import math


# ---------------------------------------------------------------------------
# Execução Principal
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 3 — EIXO 1: CENTRALIDADES, k-CORES E ÍNDICE DE RISCO (xkcd 2347)")
    print("=" * 78)

    G_full = nx.read_graphml(DATA_DIR / "rede_pypi.graphml")
    df_nodes = pd.read_csv(DATA_DIR / "nos.csv")

    G_mand = nx.DiGraph()
    G_mand.add_nodes_from(G_full.nodes(data=True))
    G_mand.add_edges_from(
        (u, v, d) for u, v, d in G_full.edges(data=True) if d.get("is_mandatory")
    )
    n = G_mand.number_of_nodes()

    print("[*] 1. Calculando centralidades direcionadas e alcance transitivo em G_mand...")
    in_deg = dict(G_mand.in_degree())
    out_deg = dict(G_mand.out_degree())
    upstream = {v: len(nx.ancestors(G_mand, v)) for v in G_mand.nodes()}
    downstream = {v: len(nx.descendants(G_mand, v)) for v in G_mand.nodes()}
    pagerank = nx.pagerank(G_mand, alpha=0.85, max_iter=500, tol=1e-10)
    hits_hubs, hits_auths = nx.hits(G_mand, max_iter=500, tol=1e-10, normalized=True)
    betweenness = nx.betweenness_centrality(G_mand, normalized=True)

    print("[*] 2. Executando decomposição em k-cores (projeção não-direcionada de G_mand)...")
    U_mand = G_mand.to_undirected()
    U_mand.remove_edges_from(nx.selfloop_edges(U_mand))
    core_num = nx.core_number(U_mand)

    df = df_nodes.copy()
    df["in_degree"] = df["node_id"].map(in_deg)
    df["out_degree"] = df["node_id"].map(out_deg)
    df["upstream_dependents"] = df["node_id"].map(upstream)
    df["indirect_dependents"] = df["upstream_dependents"] - df["in_degree"]
    df["upstream_pct"] = (100.0 * df["upstream_dependents"] / (n - 1)).round(2)
    df["amplification_ratio"] = np.where(
        df["in_degree"] > 0,
        (df["upstream_dependents"] / df["in_degree"]).round(2),
        0.0,
    )
    df["downstream_deps"] = df["node_id"].map(downstream)
    df["pagerank"] = df["node_id"].map(pagerank)
    df["hits_authority"] = df["node_id"].map(hits_auths)
    df["hits_hub"] = df["node_id"].map(hits_hubs)
    df["betweenness"] = df["node_id"].map(betweenness)
    df["k_core"] = df["node_id"].map(core_num)

    # 3. Índice de Risco Sistêmico Composto ("Efeito xkcd 2347")
    print("[*] 3. Calculando Índice de Risco Sistêmico e correlações de Spearman...")
    impact_score = 0.60 * norm_log1p(df["upstream_dependents"]) + 0.40 * norm_log1p(df["pagerank"] * 10000.0)
    fragility_score = (
        0.50 * norm_log1p(df["cve_count"])
        + 0.30 * norm_log1p(df["cve_high_critical_count"])
        + 0.20 * norm_log1p(df["days_since_last_release"].clip(lower=0))
    )
    df["impact_score"] = np.round(impact_score, 4)
    df["fragility_score"] = np.round(fragility_score, 4)
    df["systemic_risk_index"] = np.round(np.sqrt(impact_score * fragility_score), 4)

    df.to_csv(TAB_DIR / "nos_centralidades.csv", index=False)

    # Resumo k-core por casca
    kcore_rows = []
    for k_val, grp in df.groupby("k_core"):
        kcore_rows.append(
            {
                "k_core": int(k_val),
                "n_nos": int(len(grp)),
                "pct_rede": round(100.0 * len(grp) / n, 2),
                "media_in_degree": round(float(grp["in_degree"].mean()), 2),
                "media_upstream": round(float(grp["upstream_dependents"].mean()), 2),
                "mediana_downloads_30d": int(grp["downloads_30d"].median()),
                "pct_nos_com_cve": round(100.0 * float(grp["has_cve"].mean()), 2),
                "total_cves": int(grp["cve_count"].sum()),
                "exemplos_top": ", ".join(
                    grp.sort_values("upstream_dependents", ascending=False)["node_id"].head(5)
                ),
            }
        )
    df_kcore = pd.DataFrame(kcore_rows).sort_values("k_core")
    df_kcore.to_csv(TAB_DIR / "kcore_resumo.csv", index=False)

    # Top 15 consolidado por métrica
    metric_specs = [
        ("in_degree", "In-Degree"),
        ("upstream_dependents", "Alcance Transitivo"),
        ("pagerank", "PageRank Direcionado"),
        ("hits_authority", "HITS Authority"),
        ("hits_hub", "HITS Hub"),
        ("betweenness", "Betweenness Direcionada"),
        ("systemic_risk_index", "Índice de Risco Sistêmico"),
    ]
    top15_rows = []
    for col, label in metric_specs:
        top_df = df.sort_values(col, ascending=False).head(15)
        for rank, (_, r) in enumerate(top_df.iterrows(), 1):
            top15_rows.append(
                {
                    "metrica": label,
                    "rank": rank,
                    "node_id": r["node_id"],
                    "valor": round(float(r[col]), 6),
                    "in_degree": int(r["in_degree"]),
                    "upstream_dependents": int(r["upstream_dependents"]),
                    "upstream_pct": float(r["upstream_pct"]),
                    "cve_count": int(r["cve_count"]),
                    "downloads_30d": int(r["downloads_30d"]),
                    "k_core": int(r["k_core"]),
                }
            )
    pd.DataFrame(top15_rows).to_csv(TAB_DIR / "top15_centralidades.csv", index=False)

    # Dependências Ocultas (xkcd 2347: alto alcance transitivo >= 30, alta razão indireto/direto)
    df_hidden = (
        df[df["upstream_dependents"] >= 30]
        .sort_values(["amplification_ratio", "upstream_dependents"], ascending=[False, False])
        [
            [
                "node_id",
                "in_degree",
                "indirect_dependents",
                "upstream_dependents",
                "upstream_pct",
                "amplification_ratio",
                "downloads_30d",
                "cve_count",
                "days_since_last_release",
                "k_core",
            ]
        ]
        .head(25)
    )
    df_hidden.to_csv(TAB_DIR / "dependencias_ocultas_xkcd2347.csv", index=False)

    # Matriz de Correlações de Spearman + p-valores
    corr_cols = [
        "in_degree",
        "out_degree",
        "upstream_dependents",
        "downstream_deps",
        "pagerank",
        "betweenness",
        "k_core",
        "downloads_30d",
        "age_days",
        "days_since_last_release",
        "median_release_interval_days",
        "cve_count",
        "cve_high_critical_count",
    ]
    valid_corr_df = df[corr_cols].copy()
    valid_corr_df.loc[valid_corr_df["age_days"] < 0, "age_days"] = np.nan
    valid_corr_df.loc[valid_corr_df["days_since_last_release"] < 0, "days_since_last_release"] = np.nan

    n_c = len(corr_cols)
    rho_mat = np.zeros((n_c, n_c))
    pval_mat = np.zeros((n_c, n_c))
    for i in range(n_c):
        for j in range(n_c):
            sub_ij = valid_corr_df[[corr_cols[i], corr_cols[j]]].dropna()
            rho, pval = stats.spearmanr(sub_ij.iloc[:, 0], sub_ij.iloc[:, 1])
            rho_mat[i, j] = round(float(rho), 4)
            pval_mat[i, j] = float(pval)

    df_rho = pd.DataFrame(rho_mat, index=corr_cols, columns=corr_cols)
    df_pval = pd.DataFrame(pval_mat, index=corr_cols, columns=corr_cols)
    df_rho.to_csv(TAB_DIR / "correlacoes_spearman.csv")
    df_pval.to_csv(TAB_DIR / "correlacoes_spearman_pvals.csv")

    # 4. Figuras
    print("[*] 4. Gerando visualizações em alta resolução (PNG 300 DPI + PDF)...")
    plot_top_centralidades(df, df_kcore)
    plot_mapa_risco_xkcd(df)

    # Relatório resumido no console
    print("\n" + "=" * 78)
    print("TOP 10 — ALCANCE TRANSITIVO (UPSTREAM DEPENDENTS)")
    print("=" * 78)
    print(
        df.sort_values("upstream_dependents", ascending=False)[
            ["node_id", "in_degree", "indirect_dependents", "upstream_dependents", "upstream_pct", "cve_count", "k_core"]
        ]
        .head(10)
        .to_string(index=False)
    )

    print("\n" + "=" * 78)
    print("TOP 10 — DEPENDÊNCIAS OCULTAS (ALTO FATOR DE AMPLIFICAÇÃO TRANSITIVA, UPSTREAM >= 30)")
    print("=" * 78)
    print(df_hidden.head(10).to_string(index=False))

    print("\n" + "=" * 78)
    print("TOP 10 — ÍNDICE DE RISCO SISTÊMICO COMPOSTO")
    print("=" * 78)
    print(
        df.sort_values("systemic_risk_index", ascending=False)[
            ["node_id", "systemic_risk_index", "upstream_dependents", "upstream_pct", "cve_count", "cve_high_critical_count", "days_since_last_release"]
        ]
        .head(10)
        .to_string(index=False)
    )

    print("\n" + "=" * 78)
    print("DECOMPOSIÇÃO EM k-CORES (ESTRUTURA NÚCLEO-PERIFERIA)")
    print("=" * 78)
    print(df_kcore.drop(columns=["exemplos_top"]).to_string(index=False))

    print("\n" + "=" * 78)
    print("PRINCIPAIS CORRELAÇÕES DE SPEARMAN COM UPSTREAM_DEPENDENTS E CVE_COUNT")
    print("=" * 78)
    for target_col in ["upstream_dependents", "cve_count"]:
        print(f"  >> Correlação com {target_col}:")
        for c in ["in_degree", "pagerank", "betweenness", "k_core", "downloads_30d", "age_days", "days_since_last_release", "cve_count", "downstream_deps"]:
            if c == target_col:
                continue
            print(f"     {c:<26}: rho = {df_rho.loc[target_col, c]:+.4f} (p = {df_pval.loc[target_col, c]:.2e})")

    print(f"\n[✔] Fase 3 executada em {time.time() - t0:.2f} s.")


if __name__ == "__main__":
    main()
