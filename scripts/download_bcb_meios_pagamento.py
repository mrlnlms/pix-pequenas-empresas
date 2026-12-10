"""Baixa a série mensal de meios de pagamento (BC, MPV_DadosAbertos) para
data/raw/meios_pagamento/mensal.json: Pix, TED, TEC, cheque, boleto e DOC, desde jan/2019.
Quantidade em milhares e valor em R$ milhões (como publicado). Rebaixada sempre (pequena).

Uso: .venv/bin/python scripts/download_bcb_meios_pagamento.py
"""

from __future__ import annotations

import json
from pathlib import Path

import requests

URL = ("https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/"
       "MeiosdePagamentosMensalDA(AnoMes=@AnoMes)?@AnoMes='201901'&$format=json&$top=10000")
DEST = Path(__file__).resolve().parent.parent / "data" / "raw" / "meios_pagamento" / "mensal.json"

if __name__ == "__main__":
    r = requests.get(URL, timeout=120)
    r.raise_for_status()
    linhas = r.json()["value"]
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(linhas, ensure_ascii=False))
    meses = sorted(x["AnoMes"] for x in linhas)
    print(f"Meios de pagamento: {len(linhas)} meses ({meses[0]}–{meses[-1]})")
