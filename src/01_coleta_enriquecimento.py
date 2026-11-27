#!/usr/bin/env python3
"""
Fase 1 — Coleta, Limpeza, Normalização (PEP 503 / PEP 508) e Enriquecimento da Rede PyPI.

Projeto Final — Ciência das Redes (UTFPR — Prof. Ricardo Lüders)
Alunos: Bruno Correa Borges da Silva & Pedro Henrique Vogt Verolla

Saídas padronizadas (contrato em projetoFinal/.planning/PROJECT.md):
  - projetoFinal/dados/rede_pypi.graphml
  - projetoFinal/dados/nos.csv
  - projetoFinal/dados/arestas.csv
  - projetoFinal/dados/osv_vulns.csv
  - projetoFinal/dados/resumo_coleta.json
  - projetoFinal/dados/cache_pypi_compact.json
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import networkx as nx
import numpy as np
import pandas as pd
from packaging.requirements import InvalidRequirement, Requirement
from packaging.version import InvalidVersion, Version

# ---------------------------------------------------------------------------
# Configurações globais
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[1]  # projetoFinal/
DATA_DIR = ROOT_DIR / "dados"
DATA_DIR.mkdir(parents=True, exist_ok=True)

TOP_PYPI_URL = (
    "https://raw.githubusercontent.com/hugovk/top-pypi-packages/"
    "master/top-pypi-packages-30-days.min.json"
)
PYPI_JSON_URL = "https://pypi.org/pypi/{pkg}/json"
OSV_BATCH_URL = "https://api.osv.dev/v1/querybatch"
OSV_QUERY_URL = "https://api.osv.dev/v1/query"

SEED_COUNT = 1500
MAX_PYPI_CONCURRENCY = 25
MAX_OSV_CONCURRENCY = 15
CACHE_FILE = DATA_DIR / "cache_pypi_compact.json"
NOW_UTC = datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Funções auxiliares: PEP 503, PEP 508, Licenças, Domínios, CVSS
# ---------------------------------------------------------------------------
def canon(name: str) -> str:
    """Normalização canônica PEP 503 para nomes de pacotes Python."""
    return re.sub(r"[-_.]+", "-", name).lower().strip()


def parse_iso_dt(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        s = ts.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def classify_requirement(raw_req: str) -> dict[str, Any] | None:
    """
    Parseia uma entrada de requires_dist via PEP 508 (packaging.requirements.Requirement)
    e retorna target canônico, obrigatoriedade, marcador de ambiente e regime temporal.
    """
    if not raw_req or not raw_req.strip():
        return None

    has_extra_marker = False
    has_other_marker = False
    specifier_str = ""
    target_raw = ""
    specs = []

    try:
        req = Requirement(raw_req)
        target_raw = req.name
        specifier_str = str(req.specifier)
        specs = list(req.specifier)
        if req.marker is not None:
            marker_str = str(req.marker)
            # Detecta se o marcador condiciona a um extra opcional
            if re.search(r"\bextra\s*==", marker_str):
                has_extra_marker = True
            # Detecta outros marcadores (python_version, sys_platform, os_name, etc.)
            cleaned = re.sub(r"\bextra\s*==\s*['\"][^'\"]*['\"]", "", marker_str)
            if re.search(
                r"\b(python_version|python_full_version|sys_platform|os_name|"
                r"platform_system|platform_machine|implementation_name)\b",
                cleaned,
            ):
                has_other_marker = True
    except InvalidRequirement:
        # Fallback seguro para metadados legados malformados
        parts = raw_req.split(";", 1)
        head = parts[0].strip()
        marker_str = parts[1].strip() if len(parts) > 1 else ""
        if re.search(r"\bextra\s*==", marker_str):
            has_extra_marker = True
        elif marker_str:
            has_other_marker = True
        m = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?(.*)$", head)
        if not m:
            return None
        target_raw = m.group(1)
        specifier_str = m.group(2).strip()
        # Extração simplificada de operadores no fallback
        for op, ver in re.findall(r"(===|==|~=|<=|>=|!=|<|>)\s*([^\s,;]+)", specifier_str):
            specs.append((op, ver))

    target = canon(target_raw)
    if not target:
        return None

    if has_extra_marker:
        return {
            "target": target,
            "is_mandatory": False,
            "has_env_marker": has_other_marker,
            "coupling_regime": "extra",
            "specifier": specifier_str,
            "raw_req": raw_req.strip(),
        }

    # Determinação do regime temporal para dependências obrigatórias
    is_pinned = False
    has_upper_bound = False

    for sp in specs:
        if isinstance(sp, tuple):
            op, ver = sp
        else:
            op, ver = sp.operator, sp.version

        if op == "===":
            is_pinned = True
        elif op == "==":
            if ver.endswith(".*"):
                # ==1.2.* trava no minor (muito estrito); ==1.* trava no major (capped)
                segs = ver[:-2].split(".")
                if len(segs) >= 2:
                    is_pinned = True
                else:
                    has_upper_bound = True
            else:
                is_pinned = True
        elif op == "~=":
            segs = ver.split(".")
            if len(segs) >= 3:
                # ~=1.2.3 permite apenas patch dentro de 1.2.x (pin estrito)
                is_pinned = True
            else:
                # ~=1.2 equivale a >=1.2,<2.0 (teto de major -> capped)
                has_upper_bound = True
        elif op in ("<", "<="):
            has_upper_bound = True

    if is_pinned:
        regime = "pinned"
    elif has_upper_bound:
        regime = "capped"
    else:
        regime = "unpinned"

    return {
        "target": target,
        "is_mandatory": True,
        "has_env_marker": has_other_marker,
        "coupling_regime": regime,
        "specifier": specifier_str,
        "raw_req": raw_req.strip(),
    }


def classify_license(info: dict[str, Any]) -> tuple[str, str]:
    """
    Extrai licença combinando license_expression (PEP 639), classifiers e info.license,
    classificando em: permissive | copyleft | other_unknown.
    """
    candidates: list[str] = []
    lic_expr = info.get("license_expression")
    if lic_expr and isinstance(lic_expr, str) and lic_expr.strip():
        candidates.append(lic_expr.strip())

    classifiers = info.get("classifiers") or []
    lic_cls = [
        c.split("::")[-1].strip()
        for c in classifiers
        if isinstance(c, str) and c.startswith("License ::")
    ]
    if lic_cls:
        candidates.append(" | ".join(lic_cls))

    lic_field = info.get("license")
    if lic_field and isinstance(lic_field, str) and lic_field.strip():
        # Evita copiar texto integral de licença (pega 1ª linha curta)
        first_line = lic_field.strip().splitlines()[0].strip()
        if len(first_line) <= 120:
            candidates.append(first_line)
        else:
            candidates.append(first_line[:120])

    raw_label = candidates[0] if candidates else "Unknown"
    combined = " ".join(candidates).lower()

    if not combined or combined in ("unknown", "none", "other/proprietary license"):
        return raw_label[:120], "other_unknown"

    # Verifica Copyleft primeiro (em licenças duais, identificar presença de copyleft;
    # se for expressamente dual "or mit"/"or apache", trata como permissiva)
    has_permissive = bool(
        re.search(
            r"\b(mit|apache|bsd|isc|psf|python software foundation|zpl|zope|"
            r"unlicense|cc0|wtfpl|0bsd|artistic|boost|bsl|public domain|hpnd)\b",
            combined,
        )
    )
    has_copyleft = bool(
        re.search(
            r"\b(gpl|agpl|lgpl|mpl|mozilla public|gnu general|gnu lesser|"
            r"gnu affero|eupl|cddl|epl|eclipse public|copyleft)\b",
            combined,
        )
    )

    if has_copyleft and not re.search(r"\b(or)\b.*(mit|apache|bsd)", combined):
        if has_permissive and (" or " in combined or "/" in combined):
            return raw_label[:120], "permissive"
        return raw_label[:120], "copyleft"
    if has_permissive:
        return raw_label[:120], "permissive"
    return raw_label[:120], "other_unknown"


def classify_domain(pkg_name: str, info: dict[str, Any]) -> str:
    """
    Mapeia classificadores oficiais 'Topic :: ...' do PyPI (com fallback em nome/sumário)
    para 6 domínios limpos:
      data_science_ai | web_http | cloud_devops | dev_testing | system_utils | other_unknown
    """
    classifiers = [
        c.lower() for c in (info.get("classifiers") or []) if isinstance(c, str) and c.startswith("Topic ::")
    ]
    topics_blob = " | ".join(classifiers)
    text_blob = f"{pkg_name} {(info.get('summary') or '')}".lower()

    # 1. Prioridade para classificadores oficiais Topic ::
    if any(
        k in topics_blob
        for k in (
            "artificial intelligence",
            "scientific/engineering",
            "mathematics",
            "bio-informatics",
            "visualization",
            "image processing",
            "information analysis",
        )
    ):
        return "data_science_ai"

    if any(
        k in topics_blob
        for k in (
            "internet :: www/http",
            "www/http",
            "web",
            "http",
            "wsgi",
            "asgi",
            "cgi",
        )
    ):
        return "web_http"

    if any(
        k in topics_blob
        for k in (
            "systems administration",
            "distributed computing",
            "clustering",
            "monitoring",
            "networking",
        )
    ):
        return "cloud_devops"

    if any(
        k in topics_blob
        for k in (
            "software development :: testing",
            "software development :: build tools",
            "software development :: quality assurance",
            "software development :: debuggers",
            "software development :: compilers",
            "software development :: documentation",
            "software development :: code generators",
        )
    ):
        return "dev_testing"

    # 2. Heurística estruturada em nome + sumário (quando Topic é genérico como
    # "Software Development :: Libraries :: Python Modules" ou ausente)
    if re.search(
        r"\b(aws|boto|azure|google-cloud|gcp|kubernetes|k8s|docker|terraform|"
        r"ansible|opentelemetry|prometheus|datadog|sentry|airflow|ray|celery|"
        r"kafka|redis|s3|cloud|grpc|protobuf|mlflow|wandb)\b",
        text_blob,
    ):
        return "cloud_devops"

    if re.search(
        r"\b(numpy|scipy|pandas|scikit|sklearn|torch|pytorch|tensor|keras|"
        r"transformers|huggingface|openai|anthropic|langchain|llm|machine learning|"
        r"deep learning|neural|data science|dataframe|matplotlib|plotly|jupyter|"
        r"ipython|stats|statistical|bayesian|nlp|computer vision|opencv|pillow|"
        r"arrow|parquet|polars|duckdb|bio|geospatial|shapely)\b",
        text_blob,
    ):
        return "data_science_ai"

    if re.search(
        r"\b(http|https|web|fastapi|django|flask|starlette|uvicorn|gunicorn|"
        r"aiohttp|httpx|requests|urllib|werkzeug|jinja|html|xml|soup|scrape|"
        r"graphql|rest api|oauth|jwt|websocket|url|cookie|cors|browser|selenium|"
        r"playwright|email|smtp)\b",
        text_blob,
    ):
        return "web_http"

    if re.search(
        r"\b(pytest|unittest|test|testing|mock|coverage|tox|nox|mypy|ruff|flake8|"
        r"black|isort|pylint|lint|formatter|type check|typing|setuptools|wheel|"
        r"hatch|flit|poetry|pip|packaging|build|cython|sphinx|mkdocs|pre-commit|"
        r"debugger|benchmark|profiler)\b",
        text_blob,
    ):
        return "dev_testing"

    if any(
        k in topics_blob
        for k in (
            "utilities",
            "system ::",
            "security",
            "text processing",
            "database",
            "communications",
            "terminals",
            "software development :: libraries",
        )
    ) or re.search(
        r"\b(crypto|ssl|tls|cert|hash|sql|postgres|mysql|sqlite|mongo|database|"
        r"orm|yaml|json|toml|csv|regex|parser|cli|command[- ]line|terminal|"
        r"console|color|log|logging|async|concurrency|file|path|zip|tar|compress|"
        r"date|time|timezone|locale|encoding|charset|unicode|config|env|cache|"
        r"retry|schema|validation|pydantic|attrs|click|rich|tqdm|ffi|cffi)\b",
        text_blob,
    ):
        return "system_utils"

    return "other_unknown"


def extract_release_stats(releases: dict[str, Any]) -> tuple[dict[str, str], dict[str, Any]]:
    """
    Extrai mapa {versao: iso_date} (para cruzamento com OSV.dev) e estatísticas
    temporais + cadência empírica de releases (em dias).
    """
    ver_dates: dict[str, datetime] = {}
    for ver, files in (releases or {}).items():
        if not files:
            continue
        non_yanked = [f for f in files if not f.get("yanked", False)]
        target_files = non_yanked if non_yanked else files
        dts = []
        for f in target_files:
            dt = parse_iso_dt(f.get("upload_time_iso_8601") or f.get("upload_time"))
            if dt is not None:
                dts.append(dt)
        if dts:
            ver_dates[ver] = min(dts)

    if not ver_dates:
        return {}, {
            "first_release_date": "",
            "last_release_date": "",
            "age_days": -1.0,
            "days_since_last_release": -1.0,
            "total_releases": 0,
            "releases_last_2y": 0,
            "median_release_interval_days": -1.0,
            "mean_release_interval_days": -1.0,
            "has_empirical_cadence": False,
        }

    sorted_dts = sorted(ver_dates.values())
    first_dt = sorted_dts[0]
    last_dt = sorted_dts[-1]
    age_days = max(0.0, (NOW_UTC - first_dt).total_seconds() / 86400.0)
    days_since_last = max(0.0, (NOW_UTC - last_dt).total_seconds() / 86400.0)
    releases_last_2y = sum(1 for dt in sorted_dts if (NOW_UTC - dt).total_seconds() <= 730 * 86400)

    # Janela recente de 3 anos para refletir a cadência ativa de manutenção;
    # fallback para todo o histórico se houver < 3 releases recentes.
    recent_dts = [dt for dt in sorted_dts if (NOW_UTC - dt).total_seconds() <= 1095 * 86400]
    base_dts = recent_dts if len(recent_dts) >= 3 else sorted_dts

    intervals = [
        (base_dts[i] - base_dts[i - 1]).total_seconds() / 86400.0
        for i in range(1, len(base_dts))
        if (base_dts[i] - base_dts[i - 1]).total_seconds() > 600  # > 10 min evita duplicata
    ]

    if intervals:
        median_int = float(np.median(intervals))
        mean_int = float(np.mean(intervals))
        has_cadence = True
    else:
        median_int = -1.0
        mean_int = -1.0
        has_cadence = False

    ver_iso_map = {v: dt.strftime("%Y-%m-%d") for v, dt in ver_dates.items()}
    stats = {
        "first_release_date": first_dt.strftime("%Y-%m-%d"),
        "last_release_date": last_dt.strftime("%Y-%m-%d"),
        "age_days": round(age_days, 2),
        "days_since_last_release": round(days_since_last, 2),
        "total_releases": len(sorted_dts),
        "releases_last_2y": releases_last_2y,
        "median_release_interval_days": round(median_int, 2) if has_cadence else -1.0,
        "mean_release_interval_days": round(mean_int, 2) if has_cadence else -1.0,
        "has_empirical_cadence": has_cadence,
    }
    return ver_iso_map, stats


def cvss3_base_score(vector: str) -> float | None:
    """
    Calcula o CVSS v3.0 / v3.1 Base Score exatamente segundo a especificação oficial FIRST.org.
    """
    if not vector or not vector.startswith("CVSS:3."):
        return None
    parts = {}
    for token in vector.split("/")[1:]:
        if ":" in token:
            k, v = token.split(":", 1)
            parts[k] = v

    try:
        av = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.20}[parts["AV"]]
        ac = {"L": 0.77, "H": 0.44}[parts["AC"]]
        scope = parts["S"]
        pr_map = (
            {"N": 0.85, "L": 0.68, "H": 0.50}
            if scope == "C"
            else {"N": 0.85, "L": 0.62, "H": 0.27}
        )
        pr = pr_map[parts["PR"]]
        ui = {"N": 0.85, "R": 0.62}[parts["UI"]]
        c = {"N": 0.0, "L": 0.22, "H": 0.56}[parts["C"]]
        i = {"N": 0.0, "L": 0.22, "H": 0.56}[parts["I"]]
        a = {"N": 0.0, "L": 0.22, "H": 0.56}[parts["A"]]
    except KeyError:
        return None

    iss = 1.0 - (1.0 - c) * (1.0 - i) * (1.0 - a)
    if scope == "U":
        impact = 6.42 * iss
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * ((iss - 0.02) ** 15)

    if impact <= 0:
        return 0.0

    exploitability = 8.22 * av * ac * pr * ui
    if scope == "U":
        raw = min(impact + exploitability, 10.0)
    else:
        raw = min(1.08 * (impact + exploitability), 10.0)

    # Round up to 1 decimal place (spec CVSS 3.1 Roundup)
    return math.ceil(round(raw * 100000) / 10000.0) / 10.0


def score_to_severity(score: float | None) -> str:
    if score is None:
        return "UNKNOWN"
    if score >= 9.0:
        return "CRITICAL"
    if score >= 7.0:
        return "HIGH"
    if score >= 4.0:
        return "MODERATE"
    if score > 0.0:
        return "LOW"
    return "NONE"


def parse_osv_severity(vuln: dict[str, Any]) -> tuple[str, float | None]:
    """Extrai rótulo de severidade e CVSS numérico (quando disponível) de um registro OSV."""
    best_score: float | None = None
    best_label = "UNKNOWN"

    # 1. Tenta score numérico ou vetor CVSS v3
    for sev in vuln.get("severity") or []:
        s_str = str(sev.get("score") or "")
        if s_str.startswith("CVSS:3."):
            sc = cvss3_base_score(s_str)
            if sc is not None and (best_score is None or sc > best_score):
                best_score = sc
        elif s_str.startswith("CVSS:4."):
            # Aproximação qualitativa conservadora se não houver v3 ou label explícito
            if ":H/" in s_str or s_str.endswith(":H"):
                if best_label == "UNKNOWN":
                    best_label = "HIGH"
            elif ":L/" in s_str:
                if best_label == "UNKNOWN":
                    best_label = "MODERATE"
        else:
            try:
                sc = float(s_str)
                if 0.0 <= sc <= 10.0 and (best_score is None or sc > best_score):
                    best_score = sc
            except ValueError:
                pass

    if best_score is not None:
        return score_to_severity(best_score), best_score

    # 2. Verifica database_specific.severity (top-level ou affected)
    db_sev = (vuln.get("database_specific") or {}).get("severity")
    if isinstance(db_sev, str) and db_sev.strip():
        lbl = db_sev.strip().upper()
        if lbl == "MEDIUM":
            lbl = "MODERATE"
        if lbl in ("CRITICAL", "HIGH", "MODERATE", "LOW"):
            return lbl, None

    for aff in vuln.get("affected") or []:
        a_sev = (aff.get("database_specific") or {}).get("severity")
        if isinstance(a_sev, str) and a_sev.strip():
            lbl = a_sev.strip().upper()
            if lbl == "MEDIUM":
                lbl = "MODERATE"
            if lbl in ("CRITICAL", "HIGH", "MODERATE", "LOW"):
                return lbl, None

    return best_label, None


def match_version_date(ver_str: str | None, ver_iso_map: dict[str, str]) -> str:
    """Encontra data de publicação no PyPI para uma string de versão OSV."""
    if not ver_str or not ver_iso_map:
        return ""
    if ver_str == "0":
        # Convenção OSV: introduced == "0" significa desde a 1ª versão do pacote
        return min(ver_iso_map.values())
    if ver_str in ver_iso_map:
        return ver_iso_map[ver_str]
    try:
        target_v = Version(ver_str)
        for k, dt_str in ver_iso_map.items():
            try:
                if Version(k) == target_v:
                    return dt_str
            except InvalidVersion:
                continue
    except InvalidVersion:
        pass
    return ""


# ---------------------------------------------------------------------------
# Coleta Assíncrona: PyPI + Fechamento Transitivo
# ---------------------------------------------------------------------------
async def fetch_pypi_pkg(
    client: httpx.AsyncClient, sem: asyncio.Semaphore, pkg: str
) -> tuple[str, dict[str, Any] | None]:
    url = PYPI_JSON_URL.format(pkg=pkg)
    async with sem:
        for attempt in range(3):
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    info = data.get("info") or {}
                    ver_iso_map, rel_stats = extract_release_stats(data.get("releases") or {})
                    lic_raw, lic_group = classify_license(info)
                    domain = classify_domain(pkg, info)

                    parsed_reqs = []
                    for r in info.get("requires_dist") or []:
                        pr = classify_requirement(r)
                        if pr is not None and pr["target"] != pkg:
                            parsed_reqs.append(pr)

                    return pkg, {
                        "status": "ok",
                        "canonical_name": canon(info.get("name") or pkg),
                        "version": str(info.get("version") or ""),
                        "license_raw": lic_raw,
                        "license_group": lic_group,
                        "domain": domain,
                        "summary": str(info.get("summary") or "")[:160],
                        "release_stats": rel_stats,
                        "ver_iso_map": ver_iso_map,
                        "parsed_reqs": parsed_reqs,
                    }
                if resp.status_code == 404:
                    return pkg, {"status": "not_found"}
                if resp.status_code in (429, 500, 502, 503, 504):
                    await asyncio.sleep(0.5 * (2**attempt))
                    continue
                return pkg, {"status": f"http_{resp.status_code}"}
            except (httpx.RequestError, ValueError):
                await asyncio.sleep(0.5 * (2**attempt))
        return pkg, {"status": "error"}


async def collect_pypi_with_closure(seeds: list[str]) -> dict[str, dict[str, Any]]:
    cache: dict[str, dict[str, Any]] = {}
    if CACHE_FILE.exists():
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            print(f"[*] Cache PyPI carregado: {len(cache)} pacotes já armazenados.")
        except Exception:
            cache = {}

    limits = httpx.Limits(
        max_connections=MAX_PYPI_CONCURRENCY + 5,
        max_keepalive_connections=MAX_PYPI_CONCURRENCY,
    )
    sem = asyncio.Semaphore(MAX_PYPI_CONCURRENCY)

    queue = list(dict.fromkeys(seeds))
    explored: set[str] = set()
    wave = 0

    async with httpx.AsyncClient(
        limits=limits,
        timeout=httpx.Timeout(20.0),
        headers={"User-Agent": "UTFPR-CienciaDasRedes-PyPI-Study/1.0"},
        follow_redirects=True,
    ) as client:
        while queue:
            wave += 1
            to_process = [p for p in queue if p not in explored]
            if not to_process:
                break
            explored.update(to_process)

            to_fetch = [p for p in to_process if p not in cache]
            print(
                f"[*] Wave {wave}: {len(to_process)} pacotes na onda "
                f"({len(to_fetch)} a consultar na API PyPI, {len(to_process) - len(to_fetch)} em cache)..."
            )

            if to_fetch:
                tasks = [fetch_pypi_pkg(client, sem, pkg) for pkg in to_fetch]
                done_count = 0
                for coro in asyncio.as_completed(tasks):
                    pkg, res = await coro
                    if res is not None:
                        cache[pkg] = res
                    done_count += 1
                    if done_count % 250 == 0 or done_count == len(to_fetch):
                        print(f"    -> Wave {wave}: {done_count}/{len(to_fetch)} consultados...")
                # Salva cache incrementalmente ao fim de cada wave
                CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")

            # Descobre novas dependências obrigatórias para fechamento transitivo
            next_queue: list[str] = []
            for p in to_process:
                entry = cache.get(p)
                if not entry or entry.get("status") != "ok":
                    continue
                for req in entry.get("parsed_reqs") or []:
                    if req["is_mandatory"]:
                        tgt = req["target"]
                        if tgt not in explored:
                            next_queue.append(tgt)
            queue = list(dict.fromkeys(next_queue))
            print(f"    [+] Fim da Wave {wave}: {len(queue)} novas dependências obrigatórias descobertas.")

    return cache


# ---------------------------------------------------------------------------
# Coleta Assíncrona: OSV.dev (batch + detalhes + deduplicação de aliases)
# ---------------------------------------------------------------------------
async def fetch_osv_for_packages(
    valid_nodes: list[str], cache_pypi: dict[str, dict[str, Any]]
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    print(f"[*] Consultando OSV.dev (/v1/querybatch) para {len(valid_nodes)} pacotes...")
    pkgs_with_vulns: list[str] = []
    raw_advisory_total = 0

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(30.0),
        limits=httpx.Limits(max_connections=MAX_OSV_CONCURRENCY + 5),
        headers={"User-Agent": "UTFPR-CienciaDasRedes-PyPI-Study/1.0"},
    ) as client:
        # 1. Batch screening em lotes de 500
        batch_size = 500
        for i in range(0, len(valid_nodes), batch_size):
            chunk = valid_nodes[i : i + batch_size]
            payload = {
                "queries": [
                    {"package": {"name": pkg, "ecosystem": "PyPI"}} for pkg in chunk
                ]
            }
            for attempt in range(3):
                try:
                    resp = await client.post(OSV_BATCH_URL, json=payload)
                    if resp.status_code == 200:
                        results = resp.json().get("results") or []
                        for pkg, res in zip(chunk, results):
                            vulns = res.get("vulns") or []
                            if vulns:
                                pkgs_with_vulns.append(pkg)
                                raw_advisory_total += len(vulns)
                        break
                    await asyncio.sleep(0.5 * (2**attempt))
                except httpx.RequestError:
                    await asyncio.sleep(0.5 * (2**attempt))

        print(
            f"    [+] {len(pkgs_with_vulns)} pacotes possuem registros no OSV.dev "
            f"({raw_advisory_total} registros brutos antes da deduplicação de aliases)."
        )

        # 2. Query detalhada para cada pacote vulnerável
        sem = asyncio.Semaphore(MAX_OSV_CONCURRENCY)

        async def query_one(pkg: str) -> tuple[str, list[dict[str, Any]]]:
            async with sem:
                for attempt in range(3):
                    try:
                        r = await client.post(
                            OSV_QUERY_URL,
                            json={"package": {"name": pkg, "ecosystem": "PyPI"}},
                        )
                        if r.status_code == 200:
                            return pkg, r.json().get("vulns") or []
                        await asyncio.sleep(0.5 * (2**attempt))
                    except httpx.RequestError:
                        await asyncio.sleep(0.5 * (2**attempt))
                return pkg, []

        tasks = [query_one(pkg) for pkg in pkgs_with_vulns]
        detailed_by_pkg: dict[str, list[dict[str, Any]]] = {}
        done_cnt = 0
        for coro in asyncio.as_completed(tasks):
            pkg, vlist = await coro
            detailed_by_pkg[pkg] = vlist
            done_cnt += 1
            if done_cnt % 100 == 0 or done_cnt == len(pkgs_with_vulns):
                print(f"    -> OSV detalhado: {done_cnt}/{len(pkgs_with_vulns)} pacotes...")

    # 3. Deduplicação por componente conexo de aliases (ex: PYSEC + GHSA -> mesmo CVE)
    node_cve_summary: dict[str, dict[str, Any]] = {}
    vuln_rows: list[dict[str, Any]] = []
    dedup_total = 0

    sev_rank = {"CRITICAL": 4, "HIGH": 3, "MODERATE": 2, "LOW": 1, "NONE": 0, "UNKNOWN": -1}

    for pkg in valid_nodes:
        vlist = detailed_by_pkg.get(pkg) or []
        if not vlist:
            node_cve_summary[pkg] = {
                "cve_count": 0,
                "cve_high_critical_count": 0,
                "has_cve": False,
            }
            continue

        # Union-Find nos índices de vlist conectados por ID ou alias comum
        parent = list(range(len(vlist)))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        id_to_idx: dict[str, int] = {}
        for idx, v in enumerate(vlist):
            ids = {v.get("id", "")} | set(v.get("aliases") or [])
            ids.discard("")
            for ident in ids:
                if ident in id_to_idx:
                    union(idx, id_to_idx[ident])
                else:
                    id_to_idx[ident] = idx

        groups: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for idx, v in enumerate(vlist):
            groups[find(idx)].append(v)

        ver_iso_map = (cache_pypi.get(pkg) or {}).get("ver_iso_map") or {}
        pkg_hc_count = 0

        for grp in groups.values():
            dedup_total += 1
            all_ids = set()
            pub_dates = []
            mod_dates = []
            best_label = "UNKNOWN"
            best_score: float | None = None
            intro_candidates: list[str] = []
            fixed_candidates: list[str] = []

            for v in grp:
                if v.get("id"):
                    all_ids.add(v["id"])
                for a in v.get("aliases") or []:
                    all_ids.add(a)

                pdt = parse_iso_dt(v.get("published"))
                if pdt:
                    pub_dates.append(pdt)
                mdt = parse_iso_dt(v.get("modified"))
                if mdt:
                    mod_dates.append(mdt)

                lbl, sc = parse_osv_severity(v)
                if sc is not None and (best_score is None or sc > best_score):
                    best_score = sc
                if sev_rank.get(lbl, -1) > sev_rank.get(best_label, -1):
                    best_label = lbl

                for aff in v.get("affected") or []:
                    aff_pkg = canon((aff.get("package") or {}).get("name") or "")
                    if aff_pkg and aff_pkg != pkg:
                        continue
                    for rng in aff.get("ranges") or []:
                        if rng.get("type") != "ECOSYSTEM":
                            continue
                        for ev in rng.get("events") or []:
                            if "introduced" in ev and ev["introduced"] is not None:
                                intro_candidates.append(str(ev["introduced"]))
                            if "fixed" in ev and ev["fixed"] is not None:
                                fixed_candidates.append(str(ev["fixed"]))

            # Escolhe ID canônico: prefere CVE-*, senão GHSA-*, senão PYSEC-*
            cve_ids = sorted(x for x in all_ids if x.startswith("CVE-"))
            ghsa_ids = sorted(x for x in all_ids if x.startswith("GHSA-"))
            canonical_vid = (
                cve_ids[0]
                if cve_ids
                else (ghsa_ids[0] if ghsa_ids else sorted(all_ids)[0])
            )

            if best_label in ("HIGH", "CRITICAL"):
                pkg_hc_count += 1

            pub_dt = min(pub_dates) if pub_dates else None
            mod_dt = max(mod_dates) if mod_dates else None

            # Escolhe versão introduzida (mais antiga com data) e corrigida (mais recente/primeira com data)
            intro_ver = ""
            intro_date_str = ""
            for iv in intro_candidates:
                d = match_version_date(iv, ver_iso_map)
                if d and (not intro_date_str or d < intro_date_str):
                    intro_ver = iv
                    intro_date_str = d
            if not intro_ver and intro_candidates:
                intro_ver = intro_candidates[0]

            fixed_ver = ""
            fixed_date_str = ""
            for fv in fixed_candidates:
                d = match_version_date(fv, ver_iso_map)
                if d and (not fixed_date_str or d < fixed_date_str):
                    fixed_ver = fv
                    fixed_date_str = d
            if not fixed_ver and fixed_candidates:
                fixed_ver = fixed_candidates[0]

            exposure_days = np.nan
            if intro_date_str and fixed_date_str:
                d1 = datetime.strptime(intro_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                d2 = datetime.strptime(fixed_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                diff = (d2 - d1).days
                if diff >= 0:
                    exposure_days = float(diff)

            disclosure_to_fix_days = np.nan
            if pub_dt and fixed_date_str:
                d2 = datetime.strptime(fixed_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                disclosure_to_fix_days = float((d2 - pub_dt).days)

            vuln_rows.append(
                {
                    "node_id": pkg,
                    "vuln_id": canonical_vid,
                    "published_date": pub_dt.strftime("%Y-%m-%d") if pub_dt else "",
                    "modified_date": mod_dt.strftime("%Y-%m-%d") if mod_dt else "",
                    "introduced_version": intro_ver,
                    "fixed_version": fixed_ver,
                    "introduced_date": intro_date_str,
                    "fixed_date": fixed_date_str,
                    "exposure_days": exposure_days,
                    "disclosure_to_fix_days": disclosure_to_fix_days,
                    "severity_label": best_label,
                    "cvss_score": best_score if best_score is not None else np.nan,
                }
            )

        node_cve_summary[pkg] = {
            "cve_count": len(groups),
            "cve_high_critical_count": pkg_hc_count,
            "has_cve": len(groups) > 0,
        }

    osv_stats = {
        "pkgs_with_vulns": len(pkgs_with_vulns),
        "raw_advisories": raw_advisory_total,
        "deduplicated_vulns": dedup_total,
    }
    print(
        f"    [+] Deduplicação concluída: {dedup_total} vulnerabilidades únicas "
        f"(redução de {raw_advisory_total - dedup_total} duplicatas PYSEC/GHSA)."
    )
    return node_cve_summary, vuln_rows, osv_stats


# ---------------------------------------------------------------------------
# Pipeline Principal
# ---------------------------------------------------------------------------
async def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("FASE 1 — COLETA, NORMALIZAÇÃO (PEP 503/508) E ENRIQUECIMENTO DO PYPI")
    print("=" * 78)

    # 1. Baixa ranking Top PyPI Packages (BigQuery dump)
    print("[*] 1. Baixando ranking BigQuery de downloads (hugovk/top-pypi-packages)...")
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
        resp = await client.get(TOP_PYPI_URL)
        resp.raise_for_status()
        top_data = resp.json()

    rows = top_data.get("rows") or []
    downloads_map: dict[str, int] = defaultdict(int)
    ordered_canon: list[str] = []
    seen_canon: set[str] = set()
    for row in rows:
        c_name = canon(row["project"])
        downloads_map[c_name] += int(row["download_count"])
        if c_name not in seen_canon:
            seen_canon.add(c_name)
            ordered_canon.append(c_name)

    seeds = ordered_canon[:SEED_COUNT]
    seed_set = set(seeds)
    print(
        f"    [+] {len(ordered_canon)} pacotes canônicos no dump BigQuery; "
        f"{len(seeds)} seeds selecionados."
    )

    # 2. Coleta PyPI com fechamento transitivo completo das dependências obrigatórias
    print("[*] 2. Executando coleta assíncrona no PyPI com fechamento transitivo...")
    cache_pypi = await collect_pypi_with_closure(seeds)

    # Conjunto de nós válidos (apenas pacotes encontrados na API do PyPI dentro do fechamento)
    # Reconstrói exatamente os nós alcançáveis a partir dos seeds via arestas obrigatórias
    valid_nodes_set: set[str] = set()
    missing_nodes_set: set[str] = set()
    bfs = list(seeds)
    seen_bfs: set[str] = set()
    while bfs:
        curr = bfs.pop(0)
        if curr in seen_bfs:
            continue
        seen_bfs.add(curr)
        entry = cache_pypi.get(curr)
        if not entry or entry.get("status") != "ok":
            missing_nodes_set.add(curr)
            continue
        valid_nodes_set.add(curr)
        for req in entry.get("parsed_reqs") or []:
            if req["is_mandatory"]:
                tgt = req["target"]
                if tgt not in seen_bfs:
                    bfs.append(tgt)

    valid_nodes = sorted(valid_nodes_set)
    print(
        f"    [+] Fechamento concluído: {len(valid_nodes)} nós válidos "
        f"({sum(1 for n in valid_nodes if n in seed_set)} seeds + "
        f"{sum(1 for n in valid_nodes if n not in seed_set)} via fechamento transitivo; "
        f"{len(missing_nodes_set)} pacotes não encontrados/404 ignorados)."
    )

    # 3. Enriquecimento OSV.dev
    print("[*] 3. Enriquecendo nós com histórico real de CVEs via OSV.dev...")
    node_cve_summary, vuln_rows, osv_stats = await fetch_osv_for_packages(
        valid_nodes, cache_pypi
    )

    # 4. Consolidação de nós (cálculo de mediana global de cadência p/ fallback documentado)
    valid_cadences = [
        cache_pypi[n]["release_stats"]["median_release_interval_days"]
        for n in valid_nodes
        if cache_pypi[n]["release_stats"]["has_empirical_cadence"]
    ]
    global_median_cadence = float(np.median(valid_cadences)) if valid_cadences else 60.0

    node_records: list[dict[str, Any]] = []
    for n in valid_nodes:
        meta = cache_pypi[n]
        rs = meta["release_stats"]
        cve = node_cve_summary[n]
        med_cad = (
            rs["median_release_interval_days"]
            if rs["has_empirical_cadence"]
            else round(global_median_cadence, 2)
        )
        mean_cad = (
            rs["mean_release_interval_days"]
            if rs["has_empirical_cadence"]
            else round(global_median_cadence, 2)
        )
        node_records.append(
            {
                "node_id": n,
                "is_seed": n in seed_set,
                "downloads_30d": int(downloads_map.get(n, 0)),
                "license_raw": meta["license_raw"],
                "license_group": meta["license_group"],
                "domain": meta["domain"],
                "first_release_date": rs["first_release_date"],
                "last_release_date": rs["last_release_date"],
                "age_days": rs["age_days"],
                "days_since_last_release": rs["days_since_last_release"],
                "total_releases": rs["total_releases"],
                "releases_last_2y": rs["releases_last_2y"],
                "median_release_interval_days": med_cad,
                "mean_release_interval_days": mean_cad,
                "has_empirical_cadence": rs["has_empirical_cadence"],
                "cve_count": cve["cve_count"],
                "cve_high_critical_count": cve["cve_high_critical_count"],
                "has_cve": cve["has_cve"],
            }
        )

    # 5. Consolidação de arestas (prioridade: obrigatória > extra; unpinned > capped > pinned)
    regime_priority = {"unpinned": 3, "capped": 2, "pinned": 1, "extra": 0}
    edge_agg: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    dropped_external_extras = 0
    dropped_missing_mand = 0

    for src in valid_nodes:
        for req in cache_pypi[src].get("parsed_reqs") or []:
            tgt = req["target"]
            if tgt == src:
                continue
            if tgt not in valid_nodes_set:
                if req["is_mandatory"]:
                    dropped_missing_mand += 1
                else:
                    dropped_external_extras += 1
                continue
            edge_agg[(src, tgt)].append(req)

    edge_records: list[dict[str, Any]] = []
    for (src, tgt), req_list in sorted(edge_agg.items()):
        mand_reqs = [r for r in req_list if r["is_mandatory"]]
        if mand_reqs:
            is_mand = True
            # Se há múltiplas cláusulas obrigatórias p/ o mesmo alvo, usa a mais aberta p/ propagação
            best_regime = max(
                (r["coupling_regime"] for r in mand_reqs), key=lambda x: regime_priority[x]
            )
            has_env = all(r["has_env_marker"] for r in mand_reqs)
            spec = " | ".join(dict.fromkeys(r["specifier"] for r in mand_reqs if r["specifier"]))
            raw_r = " | ".join(dict.fromkeys(r["raw_req"] for r in mand_reqs))[:300]
        else:
            is_mand = False
            best_regime = "extra"
            has_env = any(r["has_env_marker"] for r in req_list)
            spec = " | ".join(dict.fromkeys(r["specifier"] for r in req_list if r["specifier"]))
            raw_r = " | ".join(dict.fromkeys(r["raw_req"] for r in req_list))[:300]

        edge_records.append(
            {
                "source": src,
                "target": tgt,
                "coupling_regime": best_regime,
                "is_mandatory": is_mand,
                "has_env_marker": has_env,
                "specifier": spec,
                "raw_req": raw_r,
            }
        )

    # 6. Construção do grafo NetworkX e exportação
    print("[*] 4. Construindo grafo NetworkX e exportando arquivos padronizados...")
    G = nx.DiGraph()
    for nr in node_records:
        nid = nr["node_id"]
        attrs = {k: v for k, v in nr.items() if k != "node_id"}
        G.add_node(nid, **attrs)

    for er in edge_records:
        G.add_edge(
            er["source"],
            er["target"],
            coupling_regime=er["coupling_regime"],
            is_mandatory=er["is_mandatory"],
            has_env_marker=er["has_env_marker"],
            specifier=er["specifier"],
            raw_req=er["raw_req"],
        )

    df_nodes = pd.DataFrame(node_records)
    df_edges = pd.DataFrame(edge_records)
    df_vulns = pd.DataFrame(vuln_rows)

    nx.write_graphml(G, DATA_DIR / "rede_pypi.graphml")
    df_nodes.to_csv(DATA_DIR / "nos.csv", index=False)
    df_edges.to_csv(DATA_DIR / "arestas.csv", index=False)
    df_vulns.to_csv(DATA_DIR / "osv_vulns.csv", index=False)

    # 7. Auto-verificação de integridade (Checklist Fase 1)
    assert G.number_of_nodes() >= 1500, f"Esperado >= 1500 nós, obtido {G.number_of_nodes()}"
    assert len({canon(n) for n in G.nodes()}) == G.number_of_nodes(), "Falha PEP 503: duplicatas!"
    assert nx.number_of_selfloops(G) == 0, "Falha: auto-laços presentes!"
    valid_regimes = {"unpinned", "capped", "pinned", "extra"}
    assert set(df_edges["coupling_regime"]).issubset(valid_regimes), "Regime inválido encontrado!"

    regime_counts = dict(Counter(df_edges["coupling_regime"]))
    lic_counts = dict(Counter(df_nodes["license_group"]))
    dom_counts = dict(Counter(df_nodes["domain"]))
    mand_edges = int(df_edges["is_mandatory"].sum())
    extra_edges = int((~df_edges["is_mandatory"]).sum())
    cadence_cov = float(df_nodes["has_empirical_cadence"].mean() * 100.0)
    valid_exp = int(df_vulns["exposure_days"].notna().sum()) if not df_vulns.empty else 0

    resumo = {
        "collected_at_utc": NOW_UTC.isoformat(),
        "elapsed_seconds": round(time.time() - t0, 2),
        "seed_target": SEED_COUNT,
        "total_nodes": G.number_of_nodes(),
        "seed_nodes_valid": int(df_nodes["is_seed"].sum()),
        "closure_nodes_added": int((~df_nodes["is_seed"]).sum()),
        "missing_404_ignored": len(missing_nodes_set),
        "total_edges_full": G.number_of_edges(),
        "mandatory_edges": mand_edges,
        "extra_edges_internal": extra_edges,
        "dropped_external_extra_edges": dropped_external_extras,
        "dropped_missing_mandatory_edges": dropped_missing_mand,
        "coupling_regimes": regime_counts,
        "license_groups": lic_counts,
        "domains": dom_counts,
        "empirical_cadence_coverage_pct": round(cadence_cov, 2),
        "global_median_release_interval_days": round(global_median_cadence, 2),
        "osv": {
            **osv_stats,
            "vulns_with_valid_exposure_days": valid_exp,
            "median_exposure_days": (
                round(float(df_vulns["exposure_days"].median()), 2) if valid_exp > 0 else -1.0
            ),
        },
        "verification": {
            "nodes_ge_1500": True,
            "pep503_zero_duplicates": True,
            "zero_selfloops": True,
            "all_regimes_valid": True,
        },
    }
    (DATA_DIR / "resumo_coleta.json").write_text(
        json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("=" * 78)
    print("RESUMO DA COLETA — FASE 1 CONCLUÍDA COM SUCESSO")
    print("=" * 78)
    print(json.dumps(resumo, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
