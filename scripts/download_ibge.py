"""Baixa do IBGE para data/raw/ibge/ (rebaixado sempre, arquivos pequenos):
- população estimada por município (agregado 6579, variável 9324), ano mais recente:
  populacao_AAAA.json
- malhas (GeoJSON, qualidade mínima) por município e por UF, para mapas:
  malha_municipios.geojson, malha_uf.geojson

Uso: .venv/bin/python scripts/download_ibge.py
"""

from __future__ import annotations

import json
from pathlib import Path

import requests

BASE = "https://servicodados.ibge.gov.br/api/v3/agregados/6579"
MALHA = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
PASTA = Path(__file__).resolve().parent.parent / "data" / "raw" / "ibge"

if __name__ == "__main__":
    ano = max(p["id"] for p in requests.get(f"{BASE}/periodos", timeout=60).json())
    r = requests.get(f"{BASE}/periodos/{ano}/variaveis/9324", params={"localidades": "N6[all]"}, timeout=180)
    r.raise_for_status()
    dados = r.json()
    PASTA.mkdir(parents=True, exist_ok=True)
    (PASTA / f"populacao_{ano}.json").write_text(json.dumps(dados, ensure_ascii=False))
    n = len(dados[0]["resultados"][0]["series"])
    print(f"IBGE população {ano}: {n} municípios")

    for nivel, nome in [("municipio", "malha_municipios"), ("UF", "malha_uf")]:
        r = requests.get(MALHA, params={"formato": "application/vnd.geo+json", "qualidade": "minima",
                                        "intrarregiao": nivel}, timeout=180)
        r.raise_for_status()
        (PASTA / f"{nome}.geojson").write_bytes(r.content)
        print(f"IBGE {nome}: {len(r.json()['features'])} polígonos")
