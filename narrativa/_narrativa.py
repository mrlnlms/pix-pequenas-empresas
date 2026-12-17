"""Base comum às páginas da narrativa.

Cada página faz `from _narrativa import *`. Reaproveita a base da apresentação
(apresentacao/_slides.py, que por sua vez traz os números do consolidado e o benchmark do time) e
só troca a pasta de exportação das figuras: aqui elas vão para narrativa/figuras/. O que é novo
nesta pasta é o perfil do universo de empresas para recrutamento (Receita Federal, CNPJ), em R,
separado em empresário individual e sociedade (EI e SOC).
"""
import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_AQUI, "..", "apresentacao"))
from _slides import *  # noqa: F401,F403  (números do consolidado, cores, BENCH, capitulo())
from _comum import SECOES_CNAE, ler

FIGURAS = os.path.join(_AQUI, "figuras")
os.makedirs(FIGURAS, exist_ok=True)


def exportar(fig, nome):
    """Salva a figura em narrativa/figuras/<nome>.png e .svg e a mostra na página."""
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(FIGURAS, f"{nome}.{ext}"), dpi=200, bbox_inches="tight",
                    facecolor="white")
    plt.close(fig)
    display(fig)


def pontos_com_faixa(valores, rotulos, figsize):
    """Pix médio entre empresas (pontos, escala log) contra a faixa do Parcelar Pix PF e o teto
    do Nubank PJ. Mesmo gráfico do slide 6 da apresentação (apresentacao/01-demanda.qmd)."""
    fig, ax = plt.subplots(figsize=figsize)
    n = len(valores)
    y = list(range(n))[::-1]
    ax.axvspan(PARCELAR_PIX["min"], PARCELAR_PIX["max"], color="#e8f1fc", zorder=0)
    ax.text(PARCELAR_PIX["min"] * 1.08, n - 0.42,
            f"Parcelar Pix CAIXA (PF): R\\$ {fmt_num(PARCELAR_PIX['min'], 0)} a "
            f"R\\$ {fmt_num(PARCELAR_PIX['max'] / 1e3, 0)} mil", ha="left", va="center",
            fontsize=8.5, color=AZUL)
    ax.axvline(NUBANK_PJ_TETO, color=LARANJA, linewidth=1.2, linestyle="--", zorder=1)
    ax.text(NUBANK_PJ_TETO * 1.06, -0.45, "teto Nubank PJ:\nR\\$ 15 mil", fontsize=8,
            color=LARANJA, va="bottom")
    # Pontos, não barras: na escala logarítmica o comprimento a partir de R$ 100 não quer dizer nada.
    ax.scatter(valores, y, color=AZUL, s=70, zorder=3)
    for yy, v in zip(y, valores):
        ax.text(v * 1.15, yy, f"R\\$ {fmt_num(v, 0)}", va="center", fontsize=9, color=TEXTO)
    ax.set_xscale("log")
    ax.set_xlim(100, 150_000)
    ax.set_ylim(-0.6, n - 0.1)
    ax.set_yticks(y, rotulos)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"R\\$ {fmt_num(v, 0)}"))
    ax.grid(axis="x", color="#ececec"); ax.grid(axis="y", color="#f3f3f3")
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Valor médio de um Pix recebido de outra empresa (escala logarítmica)")
    return fig


# --- Universo de empresas para o perfil de recrutamento (Receita Federal, CNPJ) ---------------
# Mesma definição do capítulo 1 do livro: matriz ativa, natureza jurídica de entidade empresarial.
# "Compra de fornecedor": seções CNAE em que a atividade depende de comprar mercadoria ou insumo
# (comércio, indústria, alimentação, construção). É a nossa classificação, não uma da Receita.
SECOES_FORNECEDOR = ["G", "C", "I", "F"]
REGIOES = {"Sudeste": "ES MG RJ SP", "Sul": "PR RS SC", "Nordeste": "AL BA CE MA PB PE PI RN SE",
           "Centro-Oeste": "DF GO MS MT", "Norte": "AC AM AP PA RO RR TO"}
EMPRESARIO_INDIVIDUAL = "2135"  # natureza jurídica: as Res. 601 e 602 o tratam como pessoa natural


def _universo():
    e = ler("empresas_ativas")
    e = e[e["grupo_natureza"] == "Entidade empresarial"].copy()
    cn = ler("cnaes").set_index("cnae")["descricao"]
    inicio = pd.to_datetime(e["data_inicio"], format="%Y%m%d", errors="coerce")
    ref = a2["ultimo"] + pd.offsets.MonthEnd(0)
    e["anos"] = (ref - inicio).dt.days / 365.25
    e["fornecedor"] = e["secao"].isin(SECOES_FORNECEDOR)
    e["regiao"] = e["uf"].map({u: r for r, v in REGIOES.items() for u in v.split()})

    portes = ["MEI", "Micro (exceto MEI)", "Pequeno porte"]
    e = e[e["porte_classe"].isin(portes)]
    por_porte = e.groupby("porte_classe")
    porte = pd.DataFrame({
        "empresas": por_porte.size(),
        "ei": por_porte["natureza_juridica"].apply(lambda s: (s == EMPRESARIO_INDIVIDUAL).mean()),
        "fornecedor": por_porte["fornecedor"].mean(),
    }).reindex(portes)

    # O eixo da narrativa: empresário individual (todo MEI e parte das micro e pequenas, a mesma
    # pessoa no CPF e no CNPJ, sob as Res. 601 e 602 como pessoa física) contra sociedade (quase
    # toda limitada, com patrimônio separado do dono e fora dessas regras).
    e["grupo"] = e["natureza_juridica"].eq(EMPRESARIO_INDIVIDUAL).map(
        {True: "Empresário individual", False: "Sociedade"})
    grupo, secao, regiao_alvo, cnaes = {}, {}, {}, {}
    for nome, g in e.groupby("grupo"):
        alvo = g[g["fornecedor"] & (g["anos"] >= 2)]
        grupo[nome] = {
            "empresas": len(g),
            "mei": (g["porte_classe"] == "MEI").sum(),
            "micro": (g["porte_classe"] == "Micro (exceto MEI)").sum(),
            "pequeno": (g["porte_classe"] == "Pequeno porte").sum(),
            "fornecedor": g["fornecedor"].mean(),
            "menos2": (g["anos"] < 2).mean(),
            "alvo_n": len(alvo),
            "alvo_sh": len(alvo) / len(g),
        }
        secao[nome] = g["secao"].value_counts(normalize=True)
        regiao_alvo[nome] = alvo["regiao"].value_counts(normalize=True)
        cnaes[nome] = {}
        for metade, sub in (("fornecedor", g[g["fornecedor"]]), ("servico", g[~g["fornecedor"]])):
            t = sub["cnae"].value_counts().head(6)
            cnaes[nome][metade] = pd.DataFrame({"descricao": cn.reindex(t.index).values,
                                                "sh": (t / len(g)).values}, index=t.index)
    return {
        "porte": porte,
        "grupo": pd.DataFrame(grupo).T,
        "secao": pd.DataFrame(secao).fillna(0),
        "regiao_alvo": regiao_alvo,
        "cnaes": cnaes,
        "ref": ref,
    }


R = _universo()
EI, SOC = R["grupo"].loc["Empresário individual"], R["grupo"].loc["Sociedade"]
