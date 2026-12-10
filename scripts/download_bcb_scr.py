"""Baixa o SCR.data versão 2 (BC, carteira de crédito por UF, porte, modalidade...) para
data/raw/scr/scrdata_AAAA.zip. Um arquivo por ano, desde 2020.
Idempotente: pula anos já baixados com o tamanho do servidor; o ano corrente é rebaixado se
o servidor tiver versão maior/diferente.

Uso: .venv/bin/python scripts/download_bcb_scr.py
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import requests

URL = "https://www.bcb.gov.br/pda/desig/scrdata_{ano}.zip"
PASTA = Path(__file__).resolve().parent.parent / "data" / "raw" / "scr"

if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    for ano in range(2020, date.today().year + 1):
        url = URL.format(ano=ano)
        h = requests.head(url, timeout=60)
        if h.status_code != 200:
            print(f"  {ano}: indisponível ({h.status_code})")
            continue
        tam = int(h.headers["content-length"])
        dest = PASTA / f"scrdata_{ano}.zip"
        if dest.exists() and dest.stat().st_size == tam:
            print(f"  {ano}: já baixado")
            continue
        tmp = dest.with_suffix(".part")
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for b in r.iter_content(1 << 20):
                    f.write(b)
        tmp.rename(dest)
        print(f"  {ano}: {tam / 1e6:,.0f} MB", flush=True)
