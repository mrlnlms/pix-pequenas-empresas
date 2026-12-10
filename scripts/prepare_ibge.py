"""Gera data/processed/populacao.parquet (municipio_ibge, populacao, ano) a partir do JSON
do IBGE. As malhas GeoJSON são lidas direto de data/raw/ibge/ pelos capítulos com mapa
(arquivo cru, sem transformação, já no formato de uso).

Uso: .venv/bin/python scripts/prepare_ibge.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "ibge"
OUT = ROOT / "data" / "processed"

if __name__ == "__main__":
    arq = sorted(RAW.glob("populacao_*.json"))[-1]
    dados = json.loads(arq.read_text())
    linhas = []
    for s in dados[0]["resultados"][0]["series"]:
        ano, valor = next(iter(s["serie"].items()))
        linhas.append({"municipio_ibge": int(s["localidade"]["id"]), "populacao": int(valor), "ano": int(ano)})
    df = pd.DataFrame(linhas)
    df.to_parquet(OUT / "populacao.parquet", index=False)
    print(f"populacao.parquet: {len(df)} municípios, {df['populacao'].sum():,} pessoas ({df['ano'].iloc[0]})")
