#!/usr/bin/env python3
"""
Fase 2 — Caracterização Topológica Geral, Ajuste de Lei de Potência (CSN) e Modelos Nulos.

Requisitos cobertos: TOPO-01, TOPO-02, TOPO-03
Entradas:
  - projetoFinal/dados/rede_pypi.graphml
Saídas:
  - projetoFinal/tabelas/metricas_topologicas.csv
  - projetoFinal/tabelas/comparacao_modelos_nulos.csv
  - projetoFinal/tabelas/ajuste_lei_potencia.csv
  - projetoFinal/tabelas/ciclos_e_cadeia_longa.json
  - projetoFinal/figuras/fig01_distribuicao_graus_ccdf.png (.pdf)
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from scipy import optimize, special, stats
from scipy.sparse.csgraph import shortest_path as csgraph_shortest_path

from estilo_figuras import (
    PALETTE,
    ROOT_DIR,
    TAB_DIR,
    aplicar_estilo_cientifico,
    salvar_figura,
)

DATA_DIR = ROOT_DIR / "dados"
NULL_RUNS = 20
RANDOM_SEED = 42


# ---------------------------------------------------------------------------
# Utilitários Estatísticos (Gini, Clauset-Shalizi-Newman MLE + Vuong LLR)
# ---------------------------------------------------------------------------
def gini(values: np.ndarray) -> float:
    arr = np.sort(np.asarray(values, dtype=float))
    if len(arr) == 0 or arr.sum() == 0:
        return 0.0
    n = len(arr)
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr) / (n * np.sum(arr))) - (n + 1.0) / n)


def discrete_powerlaw_mle(data: np.ndarray, min_tail_n: int = 25) -> dict[str, Any]:
    """
    Estima x_min e expoente alpha (gamma) por Máxima Verossimilhança Discreta
    (Clauset, Shalizi & Newman, SIAM Review 2009) + Teste de Vuong contra
    Exponencial discreta e Log-Normal discreta.
    """
    x_pos = np.sort(np.asarray(data, dtype=int))
    x_pos = x_pos[x_pos >= 1]
    unique_vals = np.unique(x_pos)

    best: dict[str, Any] | None = None
    best_ks = np.inf

    for xmin in unique_vals:
        tail = x_pos[x_pos >= xmin]
        n = len(tail)
        if n < min_tail_n:
            break
        sum_log = float(np.sum(np.log(tail)))

        def neg_ll(alpha: float) -> float:
            if alpha <= 1.001:
                return 1e12
            z = special.zeta(alpha, float(xmin))
            if not np.isfinite(z) or z <= 0:
                return 1e12
            return n * math.log(z) + alpha * sum_log

        res = optimize.minimize_scalar(neg_ll, bounds=(1.05, 8.0), method="bounded")
        alpha_hat = float(res.x)

        # KS entre CCDF empírica e teórica discreta para x >= xmin
        uniq_t, counts_t = np.unique(tail, return_counts=True)
        emp_cdf = np.cumsum(counts_t) / n
        z_xmin = special.zeta(alpha_hat, float(xmin))
        # Teórico: P(X <= k) = 1 - zeta(alpha, k+1) / zeta(alpha, xmin)
        theo_cdf = 1.0 - np.array([special.zeta(alpha_hat, float(k + 1)) for k in uniq_t]) / z_xmin
        ks = float(np.max(np.abs(emp_cdf - theo_cdf)))

        if ks < best_ks:
            best_ks = ks
            best = {
                "xmin": int(xmin),
                "alpha": alpha_hat,
                "n_tail": int(n),
                "frac_tail": float(n / len(x_pos)),
                "ks_stat": ks,
                "tail": tail,
            }

    assert best is not None
    tail = best["tail"]
    xmin = best["xmin"]
    alpha = best["alpha"]
    n = len(tail)

    # Erro padrão aproximado do MLE (CSN eq. 3.2)
    alpha_se = float((alpha - 1.0) / math.sqrt(n))

    # Log-verossimilhanças ponto a ponto da Lei de Potência Discreta
    z_xmin = special.zeta(alpha, float(xmin))
    ll_pl = -math.log(z_xmin) - alpha * np.log(tail)

    # Alternativa 1: Exponencial Discreta P(x) = (1 - e^-lam) e^(-lam*(x - xmin))
    mean_shift = float(np.mean(tail - xmin))
    lam_hat = math.log(1.0 + 1.0 / max(mean_shift, 1e-9))
    ll_exp = math.log(1.0 - math.exp(-lam_hat)) - lam_hat * (tail - xmin)

    diff_exp = ll_pl - ll_exp
    r_exp = float(np.sum(diff_exp))
    sd_exp = float(np.std(diff_exp, ddof=1))
    z_exp = r_exp / (math.sqrt(n) * sd_exp) if sd_exp > 0 else 0.0
    p_exp = float(2.0 * (1.0 - stats.norm.cdf(abs(z_exp))))

    # Alternativa 2: Log-Normal Discreta truncada em x >= xmin (integração [k-0.5, k+0.5])
    log_tail = np.log(tail)
    mu0, sig0 = float(np.mean(log_tail)), max(float(np.std(log_tail)), 0.3)

    def ln_log_probs(params: np.ndarray, vals: np.ndarray) -> np.ndarray:
        mu, log_sig = params
        sig = math.exp(log_sig)
        # Normalização P(X >= xmin - 0.5)
        sf_min = stats.norm.sf((math.log(xmin - 0.5) - mu) / sig)
        if sf_min <= 1e-15:
            return np.full_like(vals, -1e6, dtype=float)
        hi = stats.norm.cdf((np.log(vals + 0.5) - mu) / sig)
        lo = stats.norm.cdf((np.log(vals - 0.5) - mu) / sig)
        probs = np.maximum(hi - lo, 1e-300) / sf_min
        return np.log(probs)

    def neg_ll_ln(params: np.ndarray) -> float:
        return -float(np.sum(ln_log_probs(params, tail)))

    res_ln = optimize.minimize(
        neg_ll_ln,
        x0=np.array([mu0, math.log(sig0)]),
        method="Nelder-Mead",
        options={"maxiter": 1000},
    )
    ll_ln = ln_log_probs(res_ln.x, tail)
    diff_ln = ll_pl - ll_ln
    r_ln = float(np.sum(diff_ln))
    sd_ln = float(np.std(diff_ln, ddof=1))
    z_ln = r_ln / (math.sqrt(n) * sd_ln) if sd_ln > 0 else 0.0
    p_ln = float(2.0 * (1.0 - stats.norm.cdf(abs(z_ln))))

    return {
        "n_positive": int(len(x_pos)),
        "xmin": xmin,
        "alpha": round(alpha, 4),
        "alpha_se": round(alpha_se, 4),
        "n_tail": n,
        "frac_tail": round(best["frac_tail"], 4),
        "ks_stat": round(best["ks_stat"], 4),
        "exp_lambda": round(lam_hat, 5),
        "llr_vs_exp": round(r_exp, 3),
        "p_vs_exp": round(p_exp, 6),
        "llr_vs_lognorm": round(r_ln, 3),
        "p_vs_lognorm": round(p_ln, 6),
        "ln_mu": round(float(res_ln.x[0]), 4),
        "ln_sigma": round(math.exp(float(res_ln.x[1])), 4),
    }


# ---------------------------------------------------------------------------
# Métricas Estruturais e Modelos Nulos
# ---------------------------------------------------------------------------
def directed_path_stats(G: nx.DiGraph) -> tuple[float, int, int]:
    """Calcula comprimento médio e máximo dos caminhos mínimos direcionados entre pares alcançáveis."""
    total_len = 0
    total_pairs = 0
    max_len = 0
    for src in G.nodes():
        lengths = nx.single_source_shortest_path_length(G, src)
        for tgt, d in lengths.items():
            if d > 0:
                total_len += d
                total_pairs += 1
                if d > max_len:
                    max_len = d
    avg_len = total_len / total_pairs if total_pairs > 0 else 0.0
    return avg_len, max_len, total_pairs


def compute_graph_metrics(G: nx.DiGraph, label: str) -> tuple[dict[str, Any], dict[str, Any]]:
    n = G.number_of_nodes()
    m = G.number_of_edges()
    in_deg = np.array([d for _, d in G.in_degree()])
    out_deg = np.array([d for _, d in G.out_degree()])

    isolates = int(np.sum((in_deg == 0) & (out_deg == 0)))
    leaves_base = int(np.sum(out_deg == 0))       # Não dependem de nada (base)
    roots_top = int(np.sum(in_deg == 0))          # Ninguém depende deles (topo)

    wccs = list(nx.weakly_connected_components(G))
    sccs = list(nx.strongly_connected_components(G))
    lwcc_nodes = max(wccs, key=len)
    lscc_nodes = max(sccs, key=len)
    nontrivial_sccs = [sorted(c) for c in sccs if len(c) > 1]
    nodes_in_cycles = sum(len(c) for c in nontrivial_sccs)

    # DAG / Condensação e cadeia de dependência mais longa
    is_dag = nx.is_directed_acyclic_graph(G)
    cond = nx.condensation(G)
    longest_cond_path = nx.dag_longest_path(cond)
    # Expande a cadeia para nomes reais de pacotes (representante de cada SCC)
    mapping_members = {
        cid: sorted(cond.nodes[cid]["members"]) for cid in longest_cond_path
    }
    longest_chain_names = [
        mapping_members[cid][0]
        if len(mapping_members[cid]) == 1
        else "[" + " <-> ".join(mapping_members[cid]) + "]"
        for cid in longest_cond_path
    ]
    max_chain_depth = len(longest_cond_path) - 1

    # Projeção não-direcionada simples e LWCC não-direcionado
    U = G.to_undirected()
    U_lwcc = U.subgraph(lwcc_nodes).copy()
    avg_clust = float(nx.average_clustering(U))
    trans = float(nx.transitivity(U))
    avg_sp_u, diam_u = fast_avg_shortest_path_undirected(U_lwcc)
    recip = float(nx.overall_reciprocity(G)) if m > 0 else 0.0

    avg_sp_dir, max_sp_dir, reach_pairs = directed_path_stats(G)

    assort_u = float(nx.degree_pearson_correlation_coefficient(U))
    assort_oi = float(nx.degree_pearson_correlation_coefficient(G, x="out", y="in"))

    metrics = {
        "rede": label,
        "nos": n,
        "arestas": m,
        "densidade": round(nx.density(G), 6),
        "grau_medio_dir": round(m / n, 4),
        "in_deg_mediana": float(np.median(in_deg)),
        "in_deg_p90": float(np.percentile(in_deg, 90)),
        "in_deg_max": int(np.max(in_deg)),
        "in_deg_gini": round(gini(in_deg), 4),
        "out_deg_mediana": float(np.median(out_deg)),
        "out_deg_p90": float(np.percentile(out_deg, 90)),
        "out_deg_max": int(np.max(out_deg)),
        "out_deg_gini": round(gini(out_deg), 4),
        "nos_isolados": isolates,
        "nos_isolados_pct": round(100.0 * isolates / n, 2),
        "nos_base_kout0": leaves_base,
        "nos_base_pct": round(100.0 * leaves_base / n, 2),
        "nos_topo_kin0": roots_top,
        "nos_topo_pct": round(100.0 * roots_top / n, 2),
        "num_wcc": len(wccs),
        "lwcc_nos": len(lwcc_nodes),
        "lwcc_pct": round(100.0 * len(lwcc_nodes) / n, 2),
        "num_scc": len(sccs),
        "lscc_nos": len(lscc_nodes),
        "sccs_nao_triviais": len(nontrivial_sccs),
        "nos_em_ciclos": nodes_in_cycles,
        "eh_dag": is_dag,
        "profundidade_max_cadeia": max_chain_depth,
        "reciprocidade": round(recip, 6),
        "clusterizacao_media": round(avg_clust, 5),
        "transitividade": round(trans, 5),
        "caminho_medio_lwcc_undir": round(avg_sp_u, 4),
        "diametro_lwcc_undir": diam_u,
        "caminho_medio_dir_alcancavel": round(avg_sp_dir, 4),
        "diametro_dir_alcancavel": max_sp_dir,
        "pares_alcancaveis_dir": reach_pairs,
        "assortatividade_grau_undir": round(assort_u, 4),
        "assortatividade_out_in": round(assort_oi, 4),
    }

    details = {
        "nontrivial_sccs": nontrivial_sccs,
        "longest_chain_depth": max_chain_depth,
        "longest_chain_nodes": longest_chain_names,
    }
    return metrics, details


def directed_edge_swap_null(G: nx.DiGraph, rng: random.Random, nswap_factor: int = 8) -> nx.DiGraph:
    """
    Gera um grafo direcionado simples nulo preservando exatamente (k_in, k_out)
    de cada nó via trocas aleatórias de arestas direcionadas (Maslov-Sneppen):
      (u -> v, x -> y)  =>  (u -> y, x -> v)
    garantindo ausência de auto-laços e multiarestas.
    """
    edges = list(G.edges())
    edge_set = set(edges)
    m = len(edges)
    target_swaps = nswap_factor * m
    swaps = 0
    attempts = 0
    max_attempts = target_swaps * 10

    while swaps < target_swaps and attempts < max_attempts:
        attempts += 1
        i = rng.randrange(m)
        j = rng.randrange(m)
        if i == j:
            continue
        u, v = edges[i]
        x, y = edges[j]
        if u == y or x == v or u == x or v == y:
            continue
        if (u, y) in edge_set or (x, v) in edge_set:
            continue
        edge_set.remove((u, v))
        edge_set.remove((x, y))
        edge_set.add((u, y))
        edge_set.add((x, v))
        edges[i] = (u, y)
        edges[j] = (x, v)
        swaps += 1

    G_null = nx.DiGraph()
    G_null.add_nodes_from(G.nodes())
    G_null.add_edges_from(edges)
    return G_null


def fast_avg_shortest_path_undirected(U_sub: nx.Graph) -> tuple[float, int]:
    """Caminho médio e diâmetro exatos via scipy.sparse.csgraph (C otimizado, ~100x mais rápido)."""
    n = U_sub.number_of_nodes()
    if n <= 1:
        return 0.0, 0
    adj = nx.to_scipy_sparse_array(U_sub, format="csr")
    dist = csgraph_shortest_path(adj, directed=False, unweighted=True)
    # Soma fora da diagonal
    avg_sp = float(dist.sum() / (n * (n - 1)))
    diam = int(dist.max())
    return avg_sp, diam


def null_summary_metrics(G: nx.DiGraph) -> dict[str, float]:
    n = G.number_of_nodes()
    U = G.to_undirected()
    lwcc = max(nx.weakly_connected_components(G), key=len)
    U_lwcc = U.subgraph(lwcc)
    avg_sp_u, _ = fast_avg_shortest_path_undirected(U_lwcc)
    sccs = list(nx.strongly_connected_components(G))
    nodes_in_cycles = sum(len(c) for c in sccs if len(c) > 1)
    return {
        "clusterizacao_media": float(nx.average_clustering(U)),
        "transitividade": float(nx.transitivity(U)),
        "lwcc_pct": 100.0 * len(lwcc) / n,
        "caminho_medio_lwcc_undir": avg_sp_u,
        "assortatividade_grau_undir": float(nx.degree_pearson_correlation_coefficient(U)),
        "assortatividade_out_in": float(nx.degree_pearson_correlation_coefficient(G, x="out", y="in")),
        "reciprocidade": float(nx.overall_reciprocity(G)),
        "nos_em_ciclos_pct": 100.0 * nodes_in_cycles / n,
    }


# ---------------------------------------------------------------------------
# Visualização: CCDF Log-Log de Grau de Entrada e Saída
# ---------------------------------------------------------------------------
def plot_degree_ccdf(
    G_mand: nx.DiGraph,
    fit_in: dict[str, Any],
    fit_out: dict[str, Any],
) -> None:
    aplicar_estilo_cientifico()
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.1))

    configs = [
        (
            axes[0],
            dict(G_mand.in_degree()),
            fit_in,
            PALETTE["blue"],
            r"Grau de Entrada ($k_{\mathrm{in}}$ — dependentes diretos)",
            "(a) Distribuição de Grau de Entrada (CCDF)",
            True,
        ),
        (
            axes[1],
            dict(G_mand.out_degree()),
            fit_out,
            PALETTE["purple"],
            r"Grau de Saída ($k_{\mathrm{out}}$ — dependências diretas)",
            "(b) Distribuição de Grau de Saída (CCDF)",
            False,
        ),
    ]

    for ax, deg_dict, fit, color, xlabel, title, annotate_hubs in configs:
        vals = np.array([v for v in deg_dict.values() if v >= 1], dtype=int)
        uniq, counts = np.unique(vals, return_counts=True)
        # CCDF empírica P(K >= k)
        ccdf = np.cumsum(counts[::-1])[::-1] / len(vals)

        ax.loglog(
            uniq,
            ccdf,
            "o",
            color=color,
            markersize=5.2,
            alpha=0.85,
            markeredgecolor="white",
            markeredgewidth=0.4,
            label=f"Empírico ($n_{{k\\geq 1}}={len(vals)}$)",
        )

        # Curva teórica da Lei de Potência Discreta ajustada em k >= xmin
        xmin = fit["xmin"]
        alpha = fit["alpha"]
        frac_tail = fit["frac_tail"]
        k_grid = np.unique(np.geomspace(xmin, uniq.max(), 80).astype(int))
        z_xmin = special.zeta(alpha, float(xmin))
        pl_ccdf = frac_tail * np.array(
            [special.zeta(alpha, float(k)) / z_xmin for k in k_grid]
        )
        ax.loglog(
            k_grid,
            pl_ccdf,
            "--",
            color=PALETTE["red"],
            linewidth=2.0,
            label=(
                f"Lei de Potência MLE ($\\hat{{\\gamma}}={alpha:.2f} \\pm {fit['alpha_se']:.2f}$, "
                f"$x_{{\\min}}={xmin}$)"
            ),
        )

        # Curva de referência Exponencial Discreta na mesma cauda
        lam = fit["exp_lambda"]
        exp_ccdf = frac_tail * np.exp(-lam * (k_grid - xmin))
        mask_exp = exp_ccdf >= ccdf.min() * 0.3
        ax.loglog(
            k_grid[mask_exp],
            exp_ccdf[mask_exp],
            ":",
            color=PALETTE["slate"],
            linewidth=1.6,
            label="Exponencial (referência)",
        )

        # Anota os top 3 pacotes de maior grau em escada limpa à esquerda dos pontos
        top_items = sorted(deg_dict.items(), key=lambda x: x[1], reverse=True)[:3]
        if annotate_hubs:
            # 1º (258): abaixo/esq; 2º (111): meio/esq; 3º (102): acima/esq
            label_coords = [(55, 0.00085), (26, 0.0021), (18, 0.0052)]
        else:
            # 1º (65): abaixo/esq; 2º (57): meio/esq; 3º (34): acima/esq
            label_coords = [(18, 0.00085), (14, 0.0020), (8.5, 0.0050)]
        for idx, (pkg, deg) in enumerate(top_items):
            y_val = ccdf[np.where(uniq == deg)[0][0]]
            tx, ty = label_coords[idx]
            ax.annotate(
                f"{pkg} ({deg})",
                xy=(deg, y_val),
                xytext=(tx, ty),
                textcoords="data",
                ha="right",
                va="center",
                fontsize=8.6,
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="#E2E8F0", lw=0.6, alpha=0.92),
                arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.85, connectionstyle="arc3,rad=0.08"),
            )

        ax.set_xlabel(xlabel)
        ax.set_ylabel(r"$P(K \geq k)$")
        ax.set_title(title)
        ax.set_ylim(ccdf.min() * 0.45, 1.45)
        ax.set_xlim(0.85, uniq.max() * 1.45)
        ax.legend(loc="upper right", frameon=True, fontsize=8.8)

    fig.suptitle(
        "Rede Obrigatória do PyPI ($G_{\\mathrm{mand}}$): Cauda Pesada nas Distribuições de Grau",
        fontsize=13.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    png_p, pdf_p = salvar_figura(fig, "fig01_distribuicao_graus_ccdf")
    print(f"    [+] Figura salva: {png_p} e {pdf_p}")


# ---------------------------------------------------------------------------
# Execução Principal
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 2 — CARACTERIZAÇÃO TOPOLÓGICA E COMPARAÇÃO COM MODELOS NULOS")
    print("=" * 78)

    G_full = nx.read_graphml(DATA_DIR / "rede_pypi.graphml")
    G_mand = nx.DiGraph()
    G_mand.add_nodes_from(G_full.nodes(data=True))
    G_mand.add_edges_from(
        (u, v, d) for u, v, d in G_full.edges(data=True) if d.get("is_mandatory")
    )

    print("[*] 1. Calculando métricas estruturais globais para G_mand e G_full...")
    m_mand, det_mand = compute_graph_metrics(G_mand, "G_mand (obrigatórias)")
    m_full, det_full = compute_graph_metrics(G_full, "G_full (obrig. + extras)")

    df_topo = pd.DataFrame([m_mand, m_full])
    df_topo.to_csv(TAB_DIR / "metricas_topologicas.csv", index=False)

    ciclos_info = {
        "G_mand": det_mand,
        "G_full": det_full,
    }
    (TAB_DIR / "ciclos_e_cadeia_longa.json").write_text(
        json.dumps(ciclos_info, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(
        f"    [+] G_mand: |V|={m_mand['nos']}, |E|={m_mand['arestas']}, "
        f"LWCC={m_mand['lwcc_nos']} ({m_mand['lwcc_pct']}%), "
        f"DAG={m_mand['eh_dag']}, ciclos={m_mand['sccs_nao_triviais']} ({m_mand['nos_em_ciclos']} nós), "
        f"profundidade máx={m_mand['profundidade_max_cadeia']}"
    )
    print(
        f"    [+] G_full: |V|={m_full['nos']}, |E|={m_full['arestas']}, "
        f"LWCC={m_full['lwcc_nos']} ({m_full['lwcc_pct']}%), "
        f"DAG={m_full['eh_dag']}, ciclos={m_full['sccs_nao_triviais']} ({m_full['nos_em_ciclos']} nós)"
    )

    print("[*] 2. Ajustando distribuições de grau (MLE Discreto Clauset-Shalizi-Newman)...")
    in_degs = np.array([d for _, d in G_mand.in_degree()])
    out_degs = np.array([d for _, d in G_mand.out_degree()])
    fit_in = discrete_powerlaw_mle(in_degs, min_tail_n=25)
    fit_out = discrete_powerlaw_mle(out_degs, min_tail_n=25)

    df_pl = pd.DataFrame(
        [
            {"distribuicao": "in_degree (G_mand)", **fit_in},
            {"distribuicao": "out_degree (G_mand)", **fit_out},
        ]
    )
    df_pl.to_csv(TAB_DIR / "ajuste_lei_potencia.csv", index=False)
    print(
        f"    [+] In-degree: gamma={fit_in['alpha']} ± {fit_in['alpha_se']} (xmin={fit_in['xmin']}, "
        f"KS={fit_in['ks_stat']}, LLR vs Exp={fit_in['llr_vs_exp']} p={fit_in['p_vs_exp']}, "
        f"LLR vs LogNorm={fit_in['llr_vs_lognorm']} p={fit_in['p_vs_lognorm']})"
    )
    print(
        f"    [+] Out-degree: gamma={fit_out['alpha']} ± {fit_out['alpha_se']} (xmin={fit_out['xmin']}, "
        f"KS={fit_out['ks_stat']}, LLR vs Exp={fit_out['llr_vs_exp']} p={fit_out['p_vs_exp']}, "
        f"LLR vs LogNorm={fit_out['llr_vs_lognorm']} p={fit_out['p_vs_lognorm']})"
    )

    plot_degree_ccdf(G_mand, fit_in, fit_out)

    print(f"[*] 3. Gerando modelos nulos direcionados ({NULL_RUNS} realizações ER + {NULL_RUNS} Configuration Model)...")
    emp_null_vec = null_summary_metrics(G_mand)
    n_nodes = G_mand.number_of_nodes()
    m_edges = G_mand.number_of_edges()

    er_runs = []
    cm_runs = []
    rng = random.Random(RANDOM_SEED)

    for run_idx in range(NULL_RUNS):
        G_er = nx.gnm_random_graph(n_nodes, m_edges, seed=RANDOM_SEED + run_idx, directed=True)
        er_runs.append(null_summary_metrics(G_er))
        G_cm = directed_edge_swap_null(G_mand, rng=rng, nswap_factor=8)
        cm_runs.append(null_summary_metrics(G_cm))

    df_er = pd.DataFrame(er_runs)
    df_cm = pd.DataFrame(cm_runs)

    comp_rows = []
    for metric_key, emp_val in emp_null_vec.items():
        er_mean, er_std = float(df_er[metric_key].mean()), float(df_er[metric_key].std(ddof=1))
        cm_mean, cm_std = float(df_cm[metric_key].mean()), float(df_cm[metric_key].std(ddof=1))
        z_er = (emp_val - er_mean) / er_std if er_std > 1e-12 else np.nan
        z_cm = (emp_val - cm_mean) / cm_std if cm_std > 1e-12 else np.nan
        comp_rows.append(
            {
                "metrica": metric_key,
                "empirico_G_mand": round(emp_val, 5),
                "er_media": round(er_mean, 5),
                "er_dp": round(er_std, 5),
                "z_score_er": round(z_er, 2) if np.isfinite(z_er) else np.nan,
                "config_media": round(cm_mean, 5),
                "config_dp": round(cm_std, 5),
                "z_score_config": round(z_cm, 2) if np.isfinite(z_cm) else np.nan,
            }
        )

    df_comp = pd.DataFrame(comp_rows)
    df_comp.to_csv(TAB_DIR / "comparacao_modelos_nulos.csv", index=False)

    print("\n" + "=" * 78)
    print("COMPARAÇÃO EMPÍRICO vs. MODELOS NULOS (G_mand)")
    print("=" * 78)
    print(df_comp.to_string(index=False))
    print("\nCadeia de dependência mais longa em G_mand:")
    print("  -> ".join(det_mand["longest_chain_nodes"]))
    if det_mand["nontrivial_sccs"]:
        print("\nDependências circulares (SCCs > 1) em G_mand:")
        for scc in det_mand["nontrivial_sccs"]:
            print("  *", scc)
    print(f"\n[✔] Fase 2 executada em {time.time() - t0:.2f} s.")


if __name__ == "__main__":
    main()
