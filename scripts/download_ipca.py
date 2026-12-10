"""Baixa o IPCA mensal (SGS 433, variação % no mês, desde jan/2019) para data/raw/ipca/ipca_433.json.

Rebaixado sempre (série pequena), para pegar o último mês divulgado.
Uso: .venv/bin/python scripts/download_ipca.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import requests

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "data" / "raw" / "ipca" / "ipca_433.json"

if __name__ == "__main__":
    # Sem dataFinal a API às vezes responde 304 sem corpo; com dataFinal responde normalmente.
    hoje = date.today().strftime("%d/%m/%Y")
    r = requests.get(URL, params={"formato": "json", "dataInicial": "01/01/2019", "dataFinal": hoje}, timeout=60)
    r.raise_for_status()
    dados = r.json()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(dados, ensure_ascii=False))
    print(f"IPCA: {len(dados)} meses ({dados[0]['data']}–{dados[-1]['data']})")
