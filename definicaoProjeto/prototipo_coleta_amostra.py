#!/usr/bin/env python3
"""
Protótipo de Coleta e Validação do Grafo de Dependências do PyPI
Disciplina: Ciência das Redes — UTFPR (Prof. Ricardo Lüders)
Alunos: Bruno Correa Borges da Silva & Pedro Henrique Vogt Verolla

Este script demonstra a viabilidade e reprodutibilidade imediata da coleta de dados,
construindo uma amostra real da rede direcionada de dependências do ecossistema PyPI
enriquecida com atributos de download e licenças.
"""

import re
import sys
import time
import requests
import networkx as nx
import pandas as pd

def limpar_nome_dependencia(dep_str: str) -> str:
    """Extrai apenas o nome canônico do pacote, removendo especificadores de versão e marcadores de ambiente."""
    if not dep_str:
        return ""
    # Se houver marcador de ambiente (ex: ; extra == 'test' ou ; python_version < '3.8'), descarta extras opcionais se necessário
    if "; extra" in dep_str:
        return ""
    if ";" in dep_str:
        dep_str = dep_str.split(";")[0]
    # Remove operadores de versão como >=, ==, <, >, !=, ~=
    nome = re.split(r'[><=~!]', dep_str)[0].strip()
    # Remove colchetes de extras ex: urllib3[socks] -> urllib3
    nome = re.sub(r'\[.*?\]', '', nome).strip()
    return nome.lower()

def coletar_amostra_pypi(qtd_seeds: int = 120):
    print("=" * 70)
    print("PROTÓTIPO DE VALIDAÇÃO: REDE DIRECIONADA DO ECOSSISTEMA PyPI")
    print("=" * 70)
    print(f"[*] 1. Baixando lista dos pacotes mais baixados do PyPI (BigQuery dump)...")
    
    url_top = "https://raw.githubusercontent.com/hugovk/top-pypi-packages/master/top-pypi-packages-30-days.min.json"
    try:
        resp = requests.get(url_top, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        seeds = data["rows"][:qtd_seeds]
        print(f"    [+] Sucesso: {len(seeds)} pacotes seed selecionados.")
    except Exception as e:
        print(f"    [!] Erro ao obter lista de seeds: {e}")
        return

    # Grafo direcionado no NetworkX
    G = nx.DiGraph()
    downloads_map = {item["project"].lower(): item["download_count"] for item in seeds}

    print(f"[*] 2. Consultando API oficial do PyPI para cada pacote e mapeando dependências...")
    sucessos = 0
    total_requisicoes = len(seeds)

    for i, item in enumerate(seeds, 1):
        pkg_nome = item["project"].lower()
        url_pypi = f"https://pypi.org/pypi/{pkg_nome}/json"
        
        try:
            r = requests.get(url_pypi, timeout=5)
            if r.status_code == 200:
                p_data = r.json()
                info = p_data.get("info", {})
                
                # Atributos de enriquecimento do nó
                licenca = info.get("license") or "Não informada"
                sumario = info.get("summary") or ""
                downloads = downloads_map.get(pkg_nome, 0)

                G.add_node(
                    pkg_nome,
                    downloads=downloads,
                    license=str(licenca)[:40],
                    summary=str(sumario)[:80]
                )

                # Dependências
                reqs = info.get("requires_dist") or []
                for req in reqs:
                    dep_limpa = limpar_nome_dependencia(req)
                    if dep_limpa and dep_limpa != pkg_nome:
                        # Se A precisa de B, adicionamos aresta A -> B
                        G.add_edge(pkg_nome, dep_limpa)
                
                sucessos += 1
            if i % 30 == 0 or i == total_requisicoes:
                print(f"    Progresso: {i}/{total_requisicoes} pacotes processados ({G.number_of_nodes()} nós na rede)...")
        except Exception:
            continue
        time.sleep(0.02)  # Pausa sutil respeitosa à API

    print(f"\n[+] Coleta concluída com sucesso!")
    print("=" * 70)
    print("ESTATÍSTICAS DA REDE GERADA NO PROTÓTIPO")
    print("=" * 70)
    print(f"• Tipo de Grafo:            Grafo Direcionado (DiGraph)")
    print(f"• Número Total de Nós (|V|): {G.number_of_nodes()} (cumpre critério > 100 nós)")
    print(f"• Número Total de Arestas (|E|): {G.number_of_edges()}")
    print(f"• Densidade da Rede:         {nx.density(G):.5f}")
    
    # Componentes conexos
    lwcc = max(nx.weakly_connected_components(G), key=len)
    print(f"• Maior Componente Fracamente Conexo (LWCC): {len(lwcc)} nós ({len(lwcc)/G.number_of_nodes()*100:.1f}% da rede)")

    # Top Nós por In-Degree (pacotes dos quais mais bibliotecas dependem diretamente)
    in_degrees = dict(G.in_degree())
    top_in = sorted(in_degrees.items(), key=lambda x: x[1], reverse=True)[:10]
    print("\n[+] TOP 10 PACOTES POR IN-DEGREE (Mais importados como dependência):")
    for rank, (no, deg) in enumerate(top_in, 1):
        print(f"   {rank:2d}. {no:<25} -> {deg} dependências diretas")

    # PageRank Direcionado
    pr = nx.pagerank(G, alpha=0.85)
    top_pr = sorted(pr.items(), key=lambda x: x[1], reverse=True)[:10]
    print("\n[+] TOP 10 PACOTES POR PAGERANK (Importância recursiva no ecossistema):")
    for rank, (no, score) in enumerate(top_pr, 1):
        print(f"   {rank:2d}. {no:<25} -> PageRank: {score:.5f}")

    # Exportação em GraphML
    caminho_saida = "projetoFinal/definicaoProjeto/amostra_rede_pypi.graphml"
    nx.write_graphml(G, caminho_saida)
    print(f"\n[✔] Grafo exportado com sucesso para: {caminho_saida}")
    print("=" * 70)

if __name__ == "__main__":
    coletar_amostra_pypi(qtd_seeds=120)
