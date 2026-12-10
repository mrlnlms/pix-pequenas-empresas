"""Gera data/processed/*.parquet a partir de data/raw/ (tabelas nacionais do Pix + IPCA).

Saídas:
- transacoes.parquet: EstatisticasTransacoesPix, todos os meses, linhas como vieram da API
  (colunas renomeadas para minúsculas, `mes` como data do 1º dia do mês).
- fraudes.parquet: EstatisticasFraudesPix, um mês por linha.
- ipca.parquet: variação mensal e fator para trazer valores a preços do último mês com IPCA.

Uso: .venv/bin/python scripts/prepare_bcb_pix.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def anomes_para_data(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s.astype(str), format="%Y%m")


def preparar_transacoes() -> pd.DataFrame:
    arquivos = sorted((RAW / "estatisticas_transacoes").glob("*.json"))
    partes = [pd.DataFrame(json.loads(a.read_text())) for a in arquivos]
    df = pd.concat(partes, ignore_index=True)
    df.columns = [c.lower() for c in df.columns]
    df["mes"] = anomes_para_data(df["anomes"])
    df["valor"] = df["valor"].astype(float)
    df["quantidade"] = df["quantidade"].astype("int64")
    cat = ["pag_pfpj", "rec_pfpj", "pag_regiao", "rec_regiao", "pag_idade", "rec_idade",
           "formainiciacao", "natureza", "finalidade"]
    df[cat] = df[cat].astype("category")
    df = df.drop(columns="anomes")
    df.to_parquet(OUT / "transacoes.parquet", index=False)
    print(f"transacoes.parquet: {len(df):,} linhas, {df['mes'].min():%Y-%m} a {df['mes'].max():%Y-%m}")
    return df


def ler_mensal(pasta: str) -> pd.DataFrame:
    arquivos = sorted((RAW / pasta).glob("*.json"))
    return pd.concat([pd.DataFrame(json.loads(a.read_text())) for a in arquivos], ignore_index=True)


def preparar_municipio() -> pd.DataFrame:
    df = ler_mensal("transacoes_municipio")
    df.columns = [c.lower() for c in df.columns]
    df["mes"] = anomes_para_data(df["anomes"])
    df = df.drop(columns="anomes")
    num = [c for c in df.columns if c.startswith(("vl_", "qt_"))]
    df[num] = df[num].astype(float)
    df.to_parquet(OUT / "municipio.parquet", index=False)
    print(f"municipio.parquet: {len(df):,} linhas, {df['municipio_ibge'].nunique()} municípios, "
          f"{df['mes'].min():%Y-%m} a {df['mes'].max():%Y-%m}")
    return df


def preparar_cnae_porte() -> pd.DataFrame:
    df = ler_mensal("cnae_porte_recebedor")
    df.columns = [c.lower() for c in df.columns]
    df["mes"] = anomes_para_data(df["anomes"])
    df = df.drop(columns="anomes")
    num = ["qtpagador", "qtrecebedor", "qtlanliq", "vllanliq", "vlcompra", "vldinespec"]
    df[num] = df[num].astype(float)
    cat = ["tipopessoa", "formainic", "finalidade", "porte", "mei", "cnssecao", "mesmatit", "naturezarel"]
    df[cat] = df[cat].astype("category")
    df.to_parquet(OUT / "cnae_porte.parquet", index=False)
    print(f"cnae_porte.parquet: {len(df):,} linhas, {df['mes'].min():%Y-%m} a {df['mes'].max():%Y-%m}")
    return df


def preparar_fraudes() -> pd.DataFrame:
    df = pd.DataFrame(json.loads((RAW / "estatisticas_fraudes" / "fraudes.json").read_text()))
    df["mes"] = anomes_para_data(df["AnoMes"])
    df = df.drop(columns="AnoMes").sort_values("mes").reset_index(drop=True)
    num = [c for c in df.columns if c != "mes"]
    df[num] = df[num].astype(float)
    df.to_parquet(OUT / "fraudes.parquet", index=False)
    print(f"fraudes.parquet: {len(df)} meses, {df['mes'].min():%Y-%m} a {df['mes'].max():%Y-%m}")
    return df


def preparar_ipca() -> pd.DataFrame:
    df = pd.DataFrame(json.loads((RAW / "ipca" / "ipca_433.json").read_text()))
    df["mes"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["var_pct"] = df["valor"].astype(float)
    df = df[["mes", "var_pct"]].sort_values("mes").reset_index(drop=True)
    # índice encadeado; fator = índice do último mês / índice do mês
    df["indice"] = (1 + df["var_pct"] / 100).cumprod()
    df["fator_preco_final"] = df["indice"].iloc[-1] / df["indice"]
    df.attrs["base"] = f"{df['mes'].iloc[-1]:%Y-%m}"
    df.to_parquet(OUT / "ipca.parquet", index=False)
    print(f"ipca.parquet: {len(df)} meses, preços de {df['mes'].iloc[-1]:%Y-%m}")
    return df


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    preparar_transacoes()
    preparar_municipio()
    preparar_cnae_porte()
    preparar_fraudes()
    preparar_ipca()
