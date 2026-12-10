"""Gera data/processed/ de crédito a partir de data/raw/:

- scr_pj.parquet: SCR.data v2, só clientes PJ, somado por mês, UF (sede), porte, segmento da
  instituição, modalidade, submodalidade e seção CNAE. Valores em R$.
- juros.parquet: taxas por instituição, uma janela de 5 dias úteis por mês (ver
  download_bcb_juros.py), com segmento, modalidade, posição e taxas ao mês e ao ano.

Uso: .venv/bin/python scripts/prepare_bcb_credito.py
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

CHAVES = ["data_base", "uf", "porte", "segmento", "modalidade", "submodalidade", "cnae_ocupacao"]
VALORES = ["carteira_ativa", "carteira_inadimplencia", "ativo_problematico"]


def preparar_scr() -> pd.DataFrame:
    partes = []
    for zpath in sorted((RAW / "scr").glob("scrdata_*.zip")):
        with zipfile.ZipFile(zpath) as z:
            for nome in sorted(z.namelist()):
                df = pd.read_csv(z.open(nome), sep=";", decimal=",", encoding="utf-8-sig",
                                 usecols=["cliente"] + CHAVES + VALORES, dtype={c: str for c in CHAVES})
                df = df[df["cliente"] == "PJ"]
                partes.append(df.groupby(CHAVES, as_index=False)[VALORES].sum())
        print(f"  {zpath.name}: ok", flush=True)
    df = pd.concat(partes, ignore_index=True)
    df["mes"] = pd.to_datetime(df.pop("data_base")).dt.to_period("M").dt.to_timestamp()
    for c in CHAVES[1:]:
        df[c] = df[c].str.strip().astype("category")
    df.to_parquet(OUT / "scr_pj.parquet", index=False)
    print(f"scr_pj.parquet: {len(df):,} linhas, {df['mes'].min():%Y-%m} a {df['mes'].max():%Y-%m}")
    return df


def preparar_juros() -> pd.DataFrame:
    partes = [pd.DataFrame(json.loads(a.read_text())) for a in sorted((RAW / "juros").glob("*.json"))]
    df = pd.concat(partes, ignore_index=True)
    df = df.rename(columns={"InicioPeriodo": "inicio", "FimPeriodo": "fim", "Segmento": "segmento",
                            "Modalidade": "modalidade", "Posicao": "posicao",
                            "InstituicaoFinanceira": "instituicao", "TaxaJurosAoMes": "taxa_mes",
                            "TaxaJurosAoAno": "taxa_ano"})
    df = df[["inicio", "fim", "segmento", "modalidade", "posicao", "instituicao", "cnpj8", "taxa_mes", "taxa_ano"]]
    df["inicio"] = pd.to_datetime(df["inicio"])
    df["fim"] = pd.to_datetime(df["fim"])
    df["segmento"] = df["segmento"].str.upper()
    df[["taxa_mes", "taxa_ano"]] = df[["taxa_mes", "taxa_ano"]].astype(float)
    df.to_parquet(OUT / "juros.parquet", index=False)
    print(f"juros.parquet: {len(df):,} linhas, {df['inicio'].nunique()} janelas, "
          f"{df['inicio'].min():%Y-%m-%d} a {df['inicio'].max():%Y-%m-%d}")
    return df


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    preparar_juros()
    preparar_scr()
