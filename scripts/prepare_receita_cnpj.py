"""Gera data/processed/ da base do CNPJ (Receita Federal) a partir de data/raw/receita_cnpj/AAAA-MM/.

Lê os CSVs direto de dentro dos zips (sem descompactar no disco), em streaming.

Saídas:
- empresas_ativas.parquet: uma linha por empresa (CNPJ básico) com matriz ATIVA:
  cnpj_basico, uf, municipio_ibge, cnae (principal da matriz), secao (letra CNAE),
  natureza_juridica, grupo_natureza,
  porte_classe (MEI, Micro (exceto MEI), Pequeno porte, Demais), data_inicio.
- empresas_municipio.parquet: contagem de CNPJs ativos por município, seção CNAE, porte e grupo de
  natureza jurídica (1 administração pública, 2 entidade empresarial, 3 sem fins lucrativos,
  4 pessoa física — ex.: produtor rural com CNPJ —, 5 organização internacional).
- estabelecimentos_municipio.parquet: estabelecimentos ativos (matrizes + filiais) e matrizes
  ativas por município (cada filial conta no município onde está).
- cnaes.parquet: código CNAE (subclasse, 7 dígitos) e descrição, da tabela de CNAEs da Receita.
- receita_municipios_sem_ibge.csv (em data/processed/): códigos da Receita que não casaram com o
  IBGE, para conferência.

Definições:
- Empresa ativa = estabelecimento matriz (identificador 1) com situação cadastral 02 (ativa).
- MEI = opção pelo MEI = "S" na tabela do Simples (situação vigente no arquivo).
- Porte (tabela Empresas): 01 microempresa, 03 empresa de pequeno porte, 05 demais, 00 não
  informado. MEI separado das demais microempresas.
- Município: o código da Receita não é o do IBGE. Conversão por UF + nome normalizado (sem
  acento, hífen e apóstrofo), com o nome do IBGE vindo da tabela do Pix por município.

Uso: .venv/bin/python scripts/prepare_receita_cnpj.py [AAAA-MM]
"""

from __future__ import annotations

import difflib
import sys
import unicodedata
import zipfile
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "receita_cnpj"
OUT = ROOT / "data" / "processed"
TMP = OUT / "_receita_tmp"

COLS_ESTAB = ["cnpj_basico", "cnpj_ordem", "cnpj_dv", "matriz_filial", "nome_fantasia", "situacao",
              "data_situacao", "motivo_situacao", "cidade_exterior", "pais", "data_inicio", "cnae",
              "cnae_secundaria", "tipo_logradouro", "logradouro", "numero", "complemento", "bairro",
              "cep", "uf", "municipio_rf", "ddd1", "tel1", "ddd2", "tel2", "ddd_fax", "fax", "email",
              "situacao_especial", "data_situacao_especial"]
COLS_EMPRESA = ["cnpj_basico", "razao_social", "natureza_juridica", "qualificacao_responsavel",
                "capital_social", "porte", "ente_federativo"]
COLS_SIMPLES = ["cnpj_basico", "opcao_simples", "data_opcao_simples", "data_exclusao_simples",
                "opcao_mei", "data_opcao_mei", "data_exclusao_mei"]

# Divisão CNAE (2 primeiros dígitos) -> seção
SECOES = [("A", 1, 3), ("B", 5, 9), ("C", 10, 33), ("D", 35, 35), ("E", 36, 39), ("F", 41, 43),
          ("G", 45, 47), ("H", 49, 53), ("I", 55, 56), ("J", 58, 63), ("K", 64, 66), ("L", 68, 68),
          ("M", 69, 75), ("N", 77, 82), ("O", 84, 84), ("P", 85, 85), ("Q", 86, 88), ("R", 90, 93),
          ("S", 94, 96), ("T", 97, 97), ("U", 99, 99)]


def ler_zip(zpath: Path, nomes: list[str], usar: list[str], filtro=None, destino: Path | None = None):
    """Lê o CSV de dentro do zip em blocos; aplica `filtro` (função Table->Table); grava parquet."""
    ro = pacsv.ReadOptions(column_names=nomes, encoding="latin1", block_size=64 << 20)
    po = pacsv.ParseOptions(delimiter=";", quote_char='"')
    co = pacsv.ConvertOptions(include_columns=usar, column_types={c: pa.string() for c in usar})
    writer = None
    n = 0
    with zipfile.ZipFile(zpath) as z, z.open(z.namelist()[0]) as f:
        leitor = pacsv.open_csv(f, read_options=ro, parse_options=po, convert_options=co)
        for bloco in leitor:
            t = pa.Table.from_batches([bloco])
            if filtro is not None:
                t = filtro(t)
            if writer is None:
                writer = pq.ParquetWriter(destino, t.schema)
            writer.write_table(t)
            n += t.num_rows
    if writer:
        writer.close()
    return n


def ativo(t: pa.Table) -> pa.Table:
    import pyarrow.compute as pc
    return t.filter(pc.equal(t["situacao"], "02")).drop_columns(["situacao"])


def normalizar(nome: str) -> str:
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return " ".join(s.upper().replace("-", " ").replace("'", " ").split())


def tabela_municipios(pasta: Path, con) -> pd.DataFrame:
    """Código da Receita -> código IBGE, por UF + nome normalizado (com aproximação dentro da UF)."""
    with zipfile.ZipFile(pasta / "Municipios.zip") as z, z.open(z.namelist()[0]) as f:
        rf = pd.read_csv(f, sep=";", header=None, names=["municipio_rf", "nome"], dtype=str, encoding="latin1")
    pares = con.execute("select distinct uf, municipio_rf from read_parquet(?)", [str(TMP / "estabativo_*.parquet")]).df()
    rf = pares.merge(rf, on="municipio_rf", how="left")
    rf = rf[rf["uf"] != "EX"]
    ibge = pd.read_parquet(OUT / "municipio.parquet", columns=["municipio_ibge", "municipio", "estado_ibge"]).drop_duplicates("municipio_ibge")
    from_uf = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
               23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
               33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
    ibge["uf"] = ibge["estado_ibge"].map(from_uf)
    ibge = ibge.dropna(subset=["uf"])
    ibge["chave"] = ibge["municipio"].map(normalizar)
    rf["chave"] = rf["nome"].map(normalizar)
    # municípios que mudaram de nome e a Receita mantém o antigo (conferidos à mão)
    renomeados = {"PARATI": "PARATY", "BOA SAUDE": "JANUARIO CICCO", "ASSU": "ACU",
                  "SAO VALERIO DA NATIVIDADE": "SAO VALERIO", "FORTALEZA DO TABOCAO": "TABOCAO"}
    rf["chave"] = rf["chave"].replace(renomeados)
    m = rf.merge(ibge[["uf", "chave", "municipio_ibge"]], on=["uf", "chave"], how="left")
    # aproximação para o que não casou exato (grafias diferentes), só dentro da mesma UF
    m["aproximado"] = None
    for i in m.index[m["municipio_ibge"].isna()]:
        cand = ibge[ibge["uf"] == m.at[i, "uf"]]
        achou = difflib.get_close_matches(m.at[i, "chave"], cand["chave"].tolist(), n=1, cutoff=0.85)
        if achou:
            m.at[i, "municipio_ibge"] = cand.loc[cand["chave"] == achou[0], "municipio_ibge"].iloc[0]
            m.at[i, "aproximado"] = achou[0]
    sem = m[m["municipio_ibge"].isna()]
    sem.to_csv(OUT / "receita_municipios_sem_ibge.csv", index=False)
    aprox = m[m["aproximado"].notna()]
    print(f"  municípios: {len(m)} códigos Receita, {len(sem)} sem IBGE, {len(aprox)} por aproximação")
    if len(aprox):
        print("   ", "; ".join(f"{r.nome}/{r.uf} -> {r.aproximado}" for r in aprox.itertuples()))
    return m[["uf", "municipio_rf", "municipio_ibge"]].dropna()


if __name__ == "__main__":
    pastas = sorted(p for p in RAW.iterdir() if p.is_dir())
    pasta = RAW / sys.argv[1] if len(sys.argv) > 1 else pastas[-1]
    TMP.mkdir(parents=True, exist_ok=True)
    print(f"Receita CNPJ {pasta.name}")

    n = ler_zip(pasta / "Cnaes.zip", ["cnae", "descricao"], ["cnae", "descricao"], None,
                OUT / "cnaes.parquet")
    print(f"  Cnaes.zip: {n:,} CNAEs", flush=True)

    for z in sorted(pasta.glob("Estabelecimentos*.zip")):
        dest = TMP / f"estabativo_{z.stem[-1]}.parquet"
        if not dest.exists():
            n = ler_zip(z, COLS_ESTAB, ["cnpj_basico", "matriz_filial", "situacao", "data_inicio", "cnae",
                                         "uf", "municipio_rf"], ativo, dest)
            print(f"  {z.name}: {n:,} estabelecimentos ativos", flush=True)
    for z in sorted(pasta.glob("Empresas*.zip")):
        dest = TMP / f"empresanat_{z.stem[-1]}.parquet"
        if not dest.exists():
            n = ler_zip(z, COLS_EMPRESA, ["cnpj_basico", "natureza_juridica", "porte"], None, dest)
            print(f"  {z.name}: {n:,} empresas", flush=True)
    dest = TMP / "simples.parquet"
    if not dest.exists():
        n = ler_zip(pasta / "Simples.zip", COLS_SIMPLES, ["cnpj_basico", "opcao_simples", "opcao_mei"], None, dest)
        print(f"  Simples.zip: {n:,} linhas", flush=True)

    con = duckdb.connect()
    # o cruzamento com ~60 milhões de linhas não cabe na memória padrão: usa disco e não preserva ordem
    con.execute(f"set temp_directory='{TMP / 'duckdb'}'; set preserve_insertion_order=false; set memory_limit='4GB'")
    mun = tabela_municipios(pasta, con)
    con.register("mun", mun)
    secoes = pd.DataFrame([(d, s) for s, a, b in SECOES for d in range(a, b + 1)], columns=["divisao", "secao"])
    con.register("secoes", secoes)

    con.execute(f"""
        create table ativas as
        select e.cnpj_basico, e.uf, cast(m.municipio_ibge as integer) as municipio_ibge, e.cnae,
               s.secao, e.data_inicio, emp.natureza_juridica,
               case substr(emp.natureza_juridica, 1, 1)
                    when '1' then 'Administração pública'
                    when '2' then 'Entidade empresarial'
                    when '3' then 'Entidade sem fins lucrativos'
                    when '4' then 'Pessoa física'
                    when '5' then 'Organização internacional'
                    else 'Não informado' end as grupo_natureza,
               case when sm.opcao_mei = 'S' then 'MEI'
                    when emp.porte = '01' then 'Micro (exceto MEI)'
                    when emp.porte = '03' then 'Pequeno porte'
                    when emp.porte = '05' then 'Demais'
                    else 'Não informado' end as porte_classe
        from read_parquet('{TMP}/estabativo_*.parquet') e
        left join (select cnpj_basico, min(porte) as porte, min(natureza_juridica) as natureza_juridica
                   from read_parquet('{TMP}/empresanat_*.parquet') group by 1) emp using (cnpj_basico)
        left join (select cnpj_basico, max(opcao_mei) as opcao_mei from read_parquet('{TMP}/simples.parquet') group by 1) sm using (cnpj_basico)
        left join mun m on m.uf = e.uf and m.municipio_rf = e.municipio_rf
        left join secoes s on s.divisao = cast(substr(e.cnae, 1, 2) as integer)
        where e.matriz_filial = '1'
    """)
    con.execute(f"copy ativas to '{OUT / 'empresas_ativas.parquet'}' (format parquet)")
    con.execute(f"""
        copy (select municipio_ibge, uf, secao, porte_classe, grupo_natureza, count(*) as empresas
              from ativas group by all)
        to '{OUT / 'empresas_municipio.parquet'}' (format parquet)
    """)
    con.execute(f"""
        copy (select cast(m.municipio_ibge as integer) as municipio_ibge, e.uf,
                     count(*) as estabelecimentos, sum((e.matriz_filial = '1')::int) as matrizes
              from read_parquet('{TMP}/estabativo_*.parquet') e
              left join mun m on m.uf = e.uf and m.municipio_rf = e.municipio_rf
              group by all)
        to '{OUT / 'estabelecimentos_municipio.parquet'}' (format parquet)
    """)
    r = con.execute("""select count(*), count(municipio_ibge), sum((porte_classe = 'MEI')::int),
                              sum((secao is null)::int) from ativas""").fetchone()
    print(f"empresas_ativas.parquet: {r[0]:,} empresas ativas ({r[2]:,} MEI); "
          f"{r[0] - r[1]:,} sem município IBGE; {r[3]:,} sem seção CNAE")
    print(f"(intermediários em {TMP.relative_to(ROOT)}: podem ser apagados depois de conferir)")
