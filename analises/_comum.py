"""Leitura de data/processed/ e estilo de gráfico comuns aos capítulos."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

PROC = Path(__file__).resolve().parent.parent / "data" / "processed"

# Paleta categórica de referência (ordem fixa, validada para daltonismo nos pares adjacentes)
AZUL, LARANJA, VERDE_AGUA, AMARELO = "#257de0", "#f47230", "#00b894", "#f2a600"
CINZA = "#9c9c9c"
VERMELHO = "#c62828"  # destaque de um item (ex.: um banco) sobre a série em cinza/azul
TEXTO, TEXTO_2 = "#191919", "#666666"

MESES_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# NATUREZA: primeira letra = quem paga, última = quem recebe (P pessoa, B empresa, G governo)
NAT_EMPRESA_PAGA = ["B2B", "B2P", "B2G"]

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 10,
    "axes.edgecolor": "#d9d9d9",
    "axes.labelcolor": TEXTO_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "axes.axisbelow": True,
    "grid.color": "#ececec",
    "grid.linewidth": 0.8,
    "xtick.color": TEXTO_2,
    "ytick.color": TEXTO_2,
    "ytick.left": False,
    "lines.linewidth": 2,
    "legend.frameon": False,
    "figure.dpi": 150,
})


# Porte de quem recebe (CnaePorteRecebedor): MEI separado das demais microempresas
ORDEM_PORTE = ["MEI", "Micro (exceto MEI)", "Pequeno porte", "Demais"]


def porte_recebedor(df: pd.DataFrame) -> pd.Series:
    """Classe de porte do recebedor PJ: mei = S vira MEI; senão, pelo campo porte.
    Linhas PF, "NA" e "Outros" ficam como NaN."""
    mapa = {"Microempresa": "Micro (exceto MEI)", "Pequeno Porte": "Pequeno porte", "Demais": "Demais"}
    out = df["porte"].astype(str).map(mapa)
    out[df["mei"].astype(str) == "S"] = "MEI"
    out[df["tipopessoa"].astype(str) != "PJ"] = None
    return pd.Categorical(out, categories=ORDEM_PORTE, ordered=True)


def ler(nome: str) -> pd.DataFrame:
    """Lê data/processed/<nome>.parquet."""
    return pd.read_parquet(PROC / f"{nome}.parquet")


def transacoes() -> pd.DataFrame:
    return pd.read_parquet(PROC / "transacoes.parquet")


def fraudes() -> pd.DataFrame:
    return pd.read_parquet(PROC / "fraudes.parquet")


def ipca() -> pd.DataFrame:
    return pd.read_parquet(PROC / "ipca.parquet")


def deflacionar(df: pd.DataFrame, col: str = "valor", col_mes: str = "mes") -> pd.Series:
    """Valor a preços do último mês com IPCA divulgado.

    Meses posteriores ao último IPCA ficam sem correção (fator 1), o que equivale a assumir
    inflação zero nesses meses; o capítulo informa quando isso acontece.
    """
    ip = ipca()[["mes", "fator_preco_final"]]
    m = df[[col_mes]].merge(ip, left_on=col_mes, right_on="mes", how="left")
    ultimo = ip["mes"].max()
    sem_ipca = m[col_mes] > ultimo
    m.loc[sem_ipca, "fator_preco_final"] = 1.0
    if m["fator_preco_final"].isna().any():
        raise ValueError("mês sem IPCA antes do último IPCA divulgado")
    return df[col].to_numpy() * m["fator_preco_final"].to_numpy()


def mes_base_ipca() -> str:
    m = ipca()["mes"].max()
    return f"{MESES_PT[m.month - 1]}/{m.year}"


def fmt_mes(d: pd.Timestamp) -> str:
    return f"{MESES_PT[d.month - 1]}/{d.year}"


def fmt_num(x: float, casas: int = 1) -> str:
    """Número com vírgula decimal e ponto de milhar."""
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(x: float, casas: int = 1) -> str:
    return fmt_num(100 * x, casas) + "%"


def rotular_fim(ax, x, y, texto, cor=TEXTO, dy=0):
    ax.annotate(texto, (x, y), xytext=(6, dy), textcoords="offset points",
                va="center", fontsize=9, color=cor)


def eixo_anos(ax, inicio: pd.Timestamp, fim: pd.Timestamp, folga_meses: int = 8):
    """Eixo X de séries mensais: marcas em janeiro de cada ano dentro dos dados, espaço à
    direita para os rótulos de fim de linha."""
    anos = range(inicio.year + (inicio.month > 1), fim.year + 1)
    ax.set_xticks([pd.Timestamp(a, 1, 1) for a in anos], [str(a) for a in anos])
    ax.set_xlim(inicio, fim + pd.DateOffset(months=folga_meses))


# ---- Mapas -------------------------------------------------------------------------------
RAW_IBGE = Path(__file__).resolve().parent.parent / "data" / "raw" / "ibge"

# Divergente azul <-> vermelho com meio cinza neutro (paleta de referência)
DIVERGENTE = mpl.colors.LinearSegmentedColormap.from_list(
    "azul_vermelho", ["#0f4a96", "#519ced", "#efefef", "#f08a8a", "#b3202a"])
SEQUENCIAL = mpl.colors.LinearSegmentedColormap.from_list(
    "azul", ["#e6f0fc", "#9dc8f7", "#338ced", "#1b64be", "#0e3d7e"])


def _poligonos(nivel: str) -> list[tuple[int, list]]:
    import json
    arq = RAW_IBGE / ("malha_municipios.geojson" if nivel == "municipio" else "malha_uf.geojson")
    out = []
    for f in json.loads(arq.read_text())["features"]:
        cod = int(f["properties"]["codarea"])
        g = f["geometry"]
        partes = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        out.append((cod, [p[0] for p in partes]))  # só o anel externo
    return out


def mapa(ax, valores: pd.Series, nivel: str = "municipio", cmap=SEQUENCIAL, norm=None,
         rotulo_barra: str = "", formato_barra=None):
    """Coroplético a partir das malhas do IBGE. `valores`: Series indexada pelo código IBGE
    (7 dígitos para município, 2 para UF). Sem valor = cinza claro."""
    from matplotlib.collections import PolyCollection
    polys, cores = [], []
    norm = norm or mpl.colors.Normalize(valores.min(), valores.max())
    for cod, aneis in _poligonos(nivel):
        v = valores.get(cod)
        cor = "#f5f5f5" if v is None or pd.isna(v) else cmap(norm(v))
        for anel in aneis:
            polys.append(anel)
            cores.append(cor)
    ax.add_collection(PolyCollection(polys, facecolors=cores, edgecolors="none" if nivel == "municipio" else "white",
                                     linewidths=0.4))
    if nivel == "municipio":  # contorno dos estados por cima
        ufs = [a for _, aneis in _poligonos("uf") for a in aneis]
        ax.add_collection(PolyCollection(ufs, facecolors="none", edgecolors="white", linewidths=0.6))
    ax.set_xlim(-74.5, -34.5); ax.set_ylim(-34, 5.5)
    ax.set_aspect("equal"); ax.axis("off")
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = ax.figure.colorbar(sm, ax=ax, shrink=0.6, pad=0.01)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=TEXTO_2, length=0)
    if formato_barra:
        cb.ax.yaxis.set_major_formatter(formato_barra)
    if rotulo_barra:
        cb.set_label(rotulo_barra, color=TEXTO_2, fontsize=9)
    return cb


def tabela(df: pd.DataFrame, index: bool = True):
    """Tabela Markdown para o Quarto: sem conversão numérica (o tabulate transformaria
    "5.340" em 5.34), "$" escapado (senão vira fórmula) e sem nome de índice."""
    from IPython.display import Markdown
    df = df.copy()
    df.index.name = None
    df.columns = [str(c).replace("$", r"\$") for c in df.columns]
    df = df.map(lambda v: str(v).replace("$", r"\$"))
    return Markdown(df.to_markdown(index=index, disable_numparse=True))


_MINUSCULAS = {"de", "do", "da", "dos", "das", "e"}


def titulo(s: str) -> str:
    """"RIO DE JANEIRO" -> "Rio de Janeiro"."""
    return " ".join(p if i and p in _MINUSCULAS else p.capitalize()
                    for i, p in enumerate(s.lower().split()))


def rotular_fins(ax, x, itens: dict, min_pts: float = 11):
    """Rótulos de fim de linha sem colisão. `itens`: {texto: y}. Chamar depois de fixar os
    limites do eixo. Afasta os rótulos verticalmente até `min_pts` pontos entre eles."""
    fig = ax.figure
    px_por_pt = fig.dpi / 72
    ordem = sorted(itens.items(), key=lambda kv: kv[1])
    ys = [ax.transData.transform((0, y))[1] for _, y in ordem]  # em pixels
    gap = min_pts * px_por_pt
    pos = list(ys)
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    # recentraliza para o deslocamento médio ficar perto de zero
    desloc = sum(p - y for p, y in zip(pos, ys)) / len(pos)
    pos = [p - desloc for p in pos]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    for (texto, y), y_pix, p in zip(ordem, ys, pos):
        ax.annotate(texto, (x, y), xytext=(6, (p - y_pix) / px_por_pt), textcoords="offset points",
                    va="center", fontsize=9, color=TEXTO)


# Seções CNAE com grafia correta (as fontes do BC vêm sem acento e às vezes truncadas)
SECOES_CNAE = {
    "A": "Agropecuária, pesca e aquicultura",
    "B": "Indústrias extrativas",
    "C": "Indústrias de transformação",
    "D": "Eletricidade e gás",
    "E": "Água, esgoto e resíduos",
    "F": "Construção",
    "G": "Comércio; reparação de veículos",
    "H": "Transporte, armazenagem e correio",
    "I": "Alojamento e alimentação",
    "J": "Informação e comunicação",
    "K": "Atividades financeiras e seguros",
    "L": "Atividades imobiliárias",
    "M": "Atividades profissionais, científicas e técnicas",
    "N": "Atividades administrativas e serviços complementares",
    "O": "Administração pública",
    "P": "Educação",
    "Q": "Saúde humana e serviços sociais",
    "R": "Artes, cultura, esporte e recreação",
    "S": "Outras atividades de serviços",
    "T": "Serviços domésticos",
    "U": "Organismos internacionais",
}


UF_IBGE = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21, "PI": 22,
           "CE": 23, "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29, "MG": 31, "ES": 32,
           "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53}

# Capitais (código IBGE do município)
CAPITAIS_IBGE = {1100205, 1200401, 1302603, 1400100, 1501402, 1600303, 1721000, 2111300, 2211001,
                 2304400, 2408102, 2507507, 2611606, 2704302, 2800308, 2927408, 3106200, 3205309,
                 3304557, 3550308, 4106902, 4205407, 4314902, 5002704, 5103403, 5208707, 5300108}

# Nome do estado por código IBGE da UF
UF_NOME = {11: "Rondônia", 12: "Acre", 13: "Amazonas", 14: "Roraima", 15: "Pará", 16: "Amapá",
           17: "Tocantins", 21: "Maranhão", 22: "Piauí", 23: "Ceará", 24: "Rio Grande do Norte",
           25: "Paraíba", 26: "Pernambuco", 27: "Alagoas", 28: "Sergipe", 29: "Bahia",
           31: "Minas Gerais", 32: "Espírito Santo", 33: "Rio de Janeiro", 35: "São Paulo",
           41: "Paraná", 42: "Santa Catarina", 43: "Rio Grande do Sul", 50: "Mato Grosso do Sul",
           51: "Mato Grosso", 52: "Goiás", 53: "Distrito Federal"}
