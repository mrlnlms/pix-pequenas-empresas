"""Gera data/processed/meios_pagamento.parquet (formato longo: mes, instrumento, quantidade,
valor), convertendo para unidades (quantidade em transações, valor em R$).
Na fonte, quantidade vem em milhares e valor em R$ milhões.

Uso: .venv/bin/python scripts/prepare_bcb_meios_pagamento.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "meios_pagamento" / "mensal.json"
OUT = ROOT / "data" / "processed" / "meios_pagamento.parquet"
INSTRUMENTOS = ["Pix", "TED", "TEC", "Cheque", "Boleto", "DOC"]

if __name__ == "__main__":
    df = pd.DataFrame(json.loads(SRC.read_text()))
    df["mes"] = pd.to_datetime(df["AnoMes"], format="%Y%m")
    linhas = []
    for i in INSTRUMENTOS:
        linhas.append(pd.DataFrame({"mes": df["mes"], "instrumento": i,
                                    "quantidade": df[f"quantidade{i}"].astype(float) * 1e3,
                                    "valor": df[f"valor{i}"].astype(float) * 1e6}))
    out = pd.concat(linhas, ignore_index=True).sort_values(["mes", "instrumento"])
    out.to_parquet(OUT, index=False)
    print(f"meios_pagamento.parquet: {len(out)} linhas, {out['mes'].min():%Y-%m} a {out['mes'].max():%Y-%m}")
