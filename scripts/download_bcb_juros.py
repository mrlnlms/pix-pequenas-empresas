"""Baixa taxas de juros por instituição (BC, serviço taxaJuros v2) para data/raw/juros/.

As modalidades "diárias" (capital de giro, cheque especial, conta garantida, desconto de
duplicatas...) são publicadas em janelas móveis de 5 dias úteis, uma janela por dia útil.
Janelas vizinhas se sobrepõem, então baixamos UMA janela por mês (a primeira que começa no
mês), de nov/2020 até hoje, mais a janela mais recente. Um JSON por janela:
data/raw/juros/AAAA-MM-DD.json (data de início). Idempotente: só baixa o que falta;
a janela mais recente é sempre rebaixada.

Uso: .venv/bin/python scripts/download_bcb_juros.py
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote, urlencode

import requests

BASE = "https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata"
ROOT = Path(__file__).resolve().parent.parent
PASTA = ROOT / "data" / "raw" / "juros"


def get(url: str, params: dict) -> list[dict]:
    q = urlencode(params, quote_via=quote, safe="'$")
    r = requests.get(f"{url}?{q}", timeout=180)
    r.raise_for_status()
    return r.json()["value"]


if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    datas = get(f"{BASE}/ConsultaDatas", {"$format": "json", "$top": "100000",
                                          "$filter": "tipoModalidade eq 'D'"})
    inicios = sorted({d["inicioPeriodo"] for d in datas if d["inicioPeriodo"] >= "2020-11-01"})
    por_mes: dict[str, str] = {}
    for i in inicios:
        por_mes.setdefault(i[:7], i)
    escolhidas = sorted(set(por_mes.values()) | {inicios[-1]})
    faltam = [d for d in escolhidas if not (PASTA / f"{d}.json").exists() or d == inicios[-1]]
    print(f"Juros: {len(escolhidas)} janelas, {len(faltam)} a baixar")
    for d in faltam:
        linhas = get(f"{BASE}/TaxasJurosDiariaPorInicioPeriodo",
                     {"$format": "json", "$top": "100000", "$filter": f"InicioPeriodo eq '{d}'"})
        (PASTA / f"{d}.json").write_text(json.dumps(linhas, ensure_ascii=False))
        print(f"  {d}: {len(linhas)} linhas", flush=True)
