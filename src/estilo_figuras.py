#!/usr/bin/env python3
"""
Módulo de estilo visual padronizado para todas as figuras do Projeto Final.
Garante consistência tipográfica, paleta acessível e exportação dupla (PNG 300 DPI + PDF vetorial).
"""

from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT_DIR = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT_DIR / "figuras"
TAB_DIR = ROOT_DIR / "tabelas"
FIG_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

# Paleta editorial científica (alto contraste e amigável a daltonismo)
PALETTE = {
    "navy": "#1B365D",
    "blue": "#2563EB",
    "cyan": "#0891B2",
    "teal": "#0D9488",
    "amber": "#D97706",
    "orange": "#EA580C",
    "red": "#DC2626",
    "crimson": "#991B1B",
    "purple": "#7C3AED",
    "slate": "#475569",
    "gray": "#94A3B8",
    "light_gray": "#E2E8F0",
    "bg_soft": "#F8FAFC",
}

DOMAIN_COLORS = {
    "system_utils": "#2563EB",
    "data_science_ai": "#7C3AED",
    "cloud_devops": "#0891B2",
    "dev_testing": "#0D9488",
    "web_http": "#EA580C",
    "other_unknown": "#94A3B8",
}

DOMAIN_LABELS_PT = {
    "system_utils": "Utilitários & Sistema",
    "data_science_ai": "Ciência de Dados & IA",
    "cloud_devops": "Cloud & DevOps",
    "dev_testing": "Dev & Testes",
    "web_http": "Web & HTTP",
    "other_unknown": "Outros / Genéricos",
}

REGIME_COLORS = {
    "unpinned": "#DC2626",
    "capped": "#D97706",
    "pinned": "#0D9488",
    "extra": "#64748B",
}


def aplicar_estilo_cientifico() -> None:
    """Aplica rcParams limpos e consistentes para slides e LaTeX."""
    mpl.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "grid.alpha": 0.85,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "legend.fontsize": 9.5,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.edgecolor": "#E2E8F0",
            "legend.framealpha": 0.92,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.12,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def salvar_figura(fig: plt.Figure, nome_base: str) -> tuple[Path, Path]:
    """Salva figura em PNG (300 DPI) e PDF vetorial."""
    png_path = FIG_DIR / f"{nome_base}.png"
    pdf_path = FIG_DIR / f"{nome_base}.pdf"
    fig.savefig(png_path, dpi=300)
    fig.savefig(pdf_path)
    plt.close(fig)
    return png_path, pdf_path
