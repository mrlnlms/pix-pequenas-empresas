"""Baixa tabelas do Pix (BC, OData) para data/raw/, sem transformar.

Tabelas mensais (um JSON por mês em data/raw/<pasta>/AAAAMM.json), de nov/2020 até o último
mês completo. Idempotente: só baixa o que falta.
- EstatisticasTransacoesPix  -> estatisticas_transacoes/
- TransacoesPixPorMunicipio  -> transacoes_municipio/
- CnaePorteRecebedor         -> cnae_porte_recebedor/

EstatisticasFraudesPix: o parâmetro Database devolve todos os meses a partir dele, então uma
chamada traz a série inteira (data/raw/estatisticas_fraudes/fraudes.json). Rebaixada sempre
(arquivo pequeno), para pegar meses novos.

Uso: .venv/bin/python scripts/download_bcb_pix.py
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlencode

import requests

BASE = "https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
INICIO = (2020, 11)

# função OData -> (nome do parâmetro de mês, pasta em data/raw)
TABELAS_MENSAIS = {
    "EstatisticasTransacoesPix": ("Database", "estatisticas_transacoes"),
    "TransacoesPixPorMunicipio": ("DataBase", "transacoes_municipio"),
    "CnaePorteRecebedor": ("Database", "cnae_porte_recebedor"),
}


def meses_completos(hoje: date) -> list[str]:
    """Lista AAAAMM de nov/2020 até o mês anterior ao corrente (o corrente é parcial)."""
    ano, mes = INICIO
    fim = (hoje.year, hoje.month)
    out = []
    while (ano, mes) < fim:
        out.append(f"{ano}{mes:02d}")
        mes += 1
        if mes > 12:
            ano, mes = ano + 1, 1
    return out


def get_json(url: str, params: dict, tentativas: int = 4) -> dict:
    # A API rejeita (400) espaço codificado como "+", que é o padrão do requests: usar %20.
    query = urlencode(params, quote_via=quote, safe="'@$")
    for i in range(tentativas):
        try:
            r = requests.get(f"{url}?{query}", timeout=180)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            if i == tentativas - 1:
                raise
            espera = 5 * (i + 1)
            print(f"  erro ({e}); nova tentativa em {espera}s", file=sys.stderr)
            time.sleep(espera)
    raise RuntimeError("inalcançável")


def baixar_mes(funcao: str, param: str, anomes: str, destino: Path) -> tuple[str, int]:
    url = f"{BASE}/{funcao}({param}=@{param})"
    params = {
        f"@{param}": f"'{anomes}'",
        "$filter": f"AnoMes eq {anomes}",
        "$top": "1000000",
        "$format": "json",
    }
    linhas = get_json(url, params)["value"]
    meses = {r["AnoMes"] for r in linhas}
    if linhas and meses != {int(anomes)}:
        raise RuntimeError(f"{funcao} {anomes}: API devolveu meses {sorted(meses)}")
    if linhas:
        tmp = destino.with_suffix(".tmp")
        tmp.write_text(json.dumps(linhas, ensure_ascii=False))
        tmp.rename(destino)
    return anomes, len(linhas)


def baixar_tabela_mensal(funcao: str, meses: list[str]) -> None:
    param, nome_pasta = TABELAS_MENSAIS[funcao]
    pasta = RAW / nome_pasta
    pasta.mkdir(parents=True, exist_ok=True)
    faltam = [m for m in meses if not (pasta / f"{m}.json").exists()]
    print(f"{funcao}: {len(meses) - len(faltam)} meses já baixados, {len(faltam)} a baixar", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(baixar_mes, funcao, param, m, pasta / f"{m}.json") for m in faltam]
        for f in as_completed(futs):
            m, n = f.result()
            print(f"  {m}: {n} linhas" + ("" if n else " (vazio: mês ainda não publicado)"), flush=True)


def baixar_fraudes() -> None:
    pasta = RAW / "estatisticas_fraudes"
    pasta.mkdir(parents=True, exist_ok=True)
    url = f"{BASE}/EstatisticasFraudesPix(Database=@Database)"
    params = {"@Database": "'202011'", "$top": "10000", "$format": "json"}
    linhas = get_json(url, params)["value"]
    (pasta / "fraudes.json").write_text(json.dumps(linhas, ensure_ascii=False))
    meses = sorted(r["AnoMes"] for r in linhas)
    print(f"EstatisticasFraudesPix: {len(linhas)} meses ({meses[0]}–{meses[-1]})", flush=True)


if __name__ == "__main__":
    baixar_fraudes()
    meses = meses_completos(date.today())
    for funcao in TABELAS_MENSAIS:
        baixar_tabela_mensal(funcao, meses)
