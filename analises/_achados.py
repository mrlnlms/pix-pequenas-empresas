"""Número principal de cada capítulo, calculado num lugar só.

Os capítulos usam estas funções no Resultado, e a página inicial usa as mesmas funções nos
Principais achados, para os dois nunca mostrarem números diferentes. Cada função devolve um dict
com os valores (e, quando o capítulo precisa, os objetos intermediários do mesmo cálculo).
"""

from __future__ import annotations

from functools import cache

import holidays
import numpy as np
import pandas as pd

from _comum import (ler, transacoes, deflacionar, fmt_mes, porte_recebedor, NAT_EMPRESA_PAGA)


def _janela12(ultimo: pd.Timestamp) -> tuple[pd.Timestamp, str]:
    ini12 = ultimo - pd.DateOffset(months=11)
    return ini12, f"{fmt_mes(ini12)} a {fmt_mes(ultimo)}"


# Parcelar Pix da CAIXA: faixa de valor publicada na página oficial do produto (não é dado do BC)
PARCELAR_PIX = {"min": 300, "max": 50_000, "consulta": "10/12/2026",
                "url": "https://www.caixa.gov.br/pix/parcelar/Paginas/default.aspx"}


@cache
def cap01() -> dict:
    e = ler("empresas_municipio")
    e = e[e["grupo_natureza"] == "Entidade empresarial"]
    pop = ler("populacao")
    total = e["empresas"].sum()
    por_porte = e.groupby("porte_classe")["empresas"].sum()
    n_mei = por_porte.get("MEI", 0)
    peq = por_porte.reindex(["MEI", "Micro (exceto MEI)", "Pequeno porte"]).sum()
    return {"total": total, "n_mei": n_mei, "peq": peq,
            "mei_mil_br": n_mei / pop["populacao"].sum() * 1e3}


@cache
def cap02() -> dict:
    m = ler("municipio")
    m = m[m["estado"] != "NAO INFORMADO"]
    e = ler("empresas_municipio")
    e = e[e["grupo_natureza"] == "Entidade empresarial"]
    ultimo = m["mes"].max()
    ini12, periodo12 = _janela12(ultimo)
    nac = m.groupby("mes")["qt_pes_pagadorpj"].sum()
    u = m[m["mes"] >= ini12]
    # Razão pagadoras ÷ ativas: média mensal das pagadoras nos 12 meses, municípios com ativas
    mun = u.groupby("municipio_ibge")["qt_pes_pagadorpj"].sum() / 12
    at = e.dropna(subset=["municipio_ibge"]).groupby("municipio_ibge")["empresas"].sum()
    at.index = at.index.astype(int)
    mun = pd.DataFrame({"pag": mun}).join(at.rename("ativas"), how="left")
    return {"ultimo": ultimo, "periodo12": periodo12, "serie": nac,
            "pag_ult": nac.loc[ultimo], "pag_ano_ant": nac.loc[ultimo - pd.DateOffset(years=1)],
            "freq_12": u["qt_pagadorpj"].sum() / u["qt_pes_pagadorpj"].sum(),
            "taxa_br": mun["pag"].sum() / mun["ativas"].sum()}


@cache
def cap03() -> dict:
    c = ler("cnae_porte")
    c = c[(c["tipopessoa"] == "PJ") & (c["naturezarel"] != "Outros")].copy()
    c["porte_rec"] = porte_recebedor(c)
    c = c[c["mesmatit"] == "N"]  # sem transferências entre contas do mesmo titular
    c["origem"] = c["naturezarel"].astype(str).map({"B2B": "De empresas", "P2B": "De pessoas"})
    c = c.dropna(subset=["origem", "porte_rec"])
    ultimo = c["mes"].max()
    ini12, periodo12 = _janela12(ultimo)
    g = c[c["mes"] >= ini12].groupby(["porte_rec", "origem"], observed=True)[["vllanliq", "qtlanliq"]].sum()
    tk_porte = (g["vllanliq"] / g["qtlanliq"]).unstack("origem")
    return {"periodo12": periodo12, "tk_porte": tk_porte}


@cache
def cap04() -> dict:
    m = ler("municipio")
    ultimo = m["mes"].max()
    ini12, periodo12 = _janela12(ultimo)
    u = m[(m["mes"] >= ini12) & (m["estado"] != "NAO INFORMADO")]
    g = u.groupby("municipio_ibge")[["vl_pagadorpj", "vl_recebedorpj"]].sum()
    # Efeito de sede: a mesma proporção ponderada por população e por número de empresas, e a
    # razão das capitais contra o interior
    from _comum import CAPITAIS_IBGE
    e = ler("empresas_municipio")
    e = e[e["grupo_natureza"] == "Entidade empresarial"].dropna(subset=["municipio_ibge"])
    g = (g.join(ler("populacao").set_index("municipio_ibge")["populacao"])
          .join(e.groupby(e["municipio_ibge"].astype(int))["empresas"].sum()))
    paga_mais = g["vl_pagadorpj"] > g["vl_recebedorpj"]
    cap = g.index.isin(CAPITAIS_IBGE)
    razao = lambda x: x["vl_pagadorpj"].sum() / x["vl_recebedorpj"].sum()
    uf = u.groupby(["estado", "estado_ibge"])[["vl_pagadorpj", "vl_recebedorpj"]].sum().reset_index()
    uf["razao"] = uf["vl_pagadorpj"] / uf["vl_recebedorpj"]
    return {"periodo12": periodo12,
            "razao_nac": u["vl_pagadorpj"].sum() / u["vl_recebedorpj"].sum(),
            "sh_mun_paga_mais": paga_mais.mean(),
            "sh_pop_paga_mais": g.loc[paga_mais, "populacao"].sum() / g["populacao"].sum(),
            "sh_emp_paga_mais": g.loc[paga_mais, "empresas"].sum() / g["empresas"].sum(),
            "razao_capitais": razao(g[cap]), "razao_interior": razao(g[~cap]),
            "uf": uf.sort_values("razao").reset_index(drop=True)}


@cache
def cap05() -> dict:
    c = ler("cnae_porte")
    c = c[c["naturezarel"] == "B2B"].copy()
    c["valor_real"] = deflacionar(c, col="vllanliq")
    tit = (c.groupby(["mes", "mesmatit"], observed=True)[["qtlanliq", "valor_real"]].sum()
             .unstack("mesmatit"))
    outras = pd.DataFrame({"quantidade": tit["qtlanliq"]["N"], "valor_real": tit["valor_real"]["N"]})
    proprias = pd.DataFrame({"quantidade": tit["qtlanliq"]["S"], "valor_real": tit["valor_real"]["S"]})

    def cresc12(df):
        """Crescimento dos 12 meses acumulados contra os 12 meses anteriores."""
        a = df.rolling(12).sum()
        return a / a.shift(12) - 1

    ultimo = outras.index.max()
    return {"c": c, "outras": outras, "proprias": proprias, "cresc12": cresc12,
            "ultimo": ultimo, "um_ano": ultimo - pd.DateOffset(years=1),
            "g_out": cresc12(outras), "g_pro": cresc12(proprias)}


@cache
def cap06() -> dict:
    # Destino do pagamento: CnaePorteRecebedor separa mesma titularidade (recorte do capítulo 7)
    c = ler("cnae_porte")
    c = c[c["naturezarel"].isin(NAT_EMPRESA_PAGA)].copy()
    nat = c["naturezarel"].astype(str)
    c["destino"] = nat.map({"B2B": "Outras empresas", "B2P": "Pessoas (B2P)", "B2G": "Governo (B2G)"})
    c.loc[(nat == "B2B") & (c["mesmatit"] == "S"), "destino"] = "Mesmo titular"
    destinos = ["Outras empresas", "Mesmo titular", "Pessoas (B2P)", "Governo (B2G)"]
    c["valor_real"] = deflacionar(c, "vllanliq")
    s = c.groupby(["mes", "destino"])["valor_real"].sum().unstack()[destinos]
    s["Total"] = s.sum(axis=1)

    inicio = pd.Timestamp("2022-01-01")  # 2020–2021: Pix em implantação acelerada

    # Dias úteis: segunda a sexta menos feriados nacionais (holidays.Brazil). Carnaval à parte,
    # porque não é feriado nacional mas não tem expediente bancário.
    anos_cal = range(s.index.min().year, s.index.max().year + 2)
    feriados = list(holidays.Brazil(years=anos_cal).keys())
    carnaval = [d for d, n in holidays.Brazil(years=anos_cal, categories=("optional",)).items()
                if n == "Carnaval"]

    def dias_uteis(fer):
        return pd.Series({m: np.busday_count(m.date(), (m + pd.offsets.MonthBegin()).date(), holidays=fer)
                          for m in s.index})

    def indice(x):
        """Razão para a média móvel centrada de 12 meses (2x12): tira a tendência e sobra o
        efeito do mês. Só meses com janela completa, a partir de `inicio`."""
        mm = x.rolling(12, center=True).mean().rolling(2).mean().shift(-1)
        r = (x / mm).dropna()
        return r[r.index >= inicio]

    def perfil(r):
        return r.groupby(r.index.month).mean()

    r_mes = indice(s)                                                     # total do mês
    r_du = indice(s.div(dias_uteis(feriados), axis=0))                    # por dia útil
    r_carn = indice(s.div(dias_uteis(feriados + carnaval), axis=0))       # por dia útil, sem Carnaval
    p_mes, p_du, p_carn = perfil(r_mes), perfil(r_du), perfil(r_carn)
    pa = p_du["Outras empresas"]  # recorte principal: B2B entre empresas diferentes, por dia útil
    ordem = pa.sort_values()
    return {"c": c, "s": s, "destinos": destinos, "inicio": inicio,
            "r_mes": r_mes, "r_du": r_du, "r_carn": r_carn, "p_mes": p_mes, "p_du": p_du, "p_carn": p_carn,
            "periodo": f"{fmt_mes(r_du.index.min())} a {fmt_mes(r_du.index.max())}",
            "pa": pa, "topo": ordem.index[-1], "topo2": ordem.index[-2],
            "fundo": ordem.index[0], "fundo2": ordem.index[1]}


@cache
def cap07() -> dict:
    c = ler("cnae_porte")
    emp = c[c["naturezarel"].isin(NAT_EMPRESA_PAGA)].copy()
    nat = emp["naturezarel"].astype(str)
    emp["destino"] = nat.map({"B2B": "Outras empresas", "B2P": "Pessoas", "B2G": "Governo"})
    emp.loc[(nat == "B2B") & (emp["mesmatit"] == "S"), "destino"] = "Mesmo titular"
    ultimo = emp["mes"].max()
    ini12, periodo12 = _janela12(ultimo)
    dest12 = (emp[emp["mes"] >= ini12].groupby("destino")[["vllanliq", "qtlanliq"]].sum()
                 .loc[["Outras empresas", "Mesmo titular", "Pessoas", "Governo"]])
    return {"emp": emp, "ultimo": ultimo, "ini12": ini12, "periodo12": periodo12,
            "dest12": dest12, "dest12_sh": dest12 / dest12.sum()}


@cache
def cap08() -> dict:
    c = ler("cnae_porte")
    c = c[c["naturezarel"] != "Outros"].copy()
    ultimo = c["mes"].max()
    ini12, periodo12 = _janela12(ultimo)
    b2b12 = c[(c["mes"] >= ini12) & (c["naturezarel"] == "B2B")]
    g = b2b12.groupby("mesmatit", observed=True)["vllanliq"].sum()
    return {"periodo12": periodo12, "sh_b2b_s": g["S"] / g.sum(), "vl_b2b_s": g["S"]}


def ao_ano(taxa_mes):
    return (1 + taxa_mes / 100) ** 12 - 1


MODS_JUROS = {
    ("PESSOA JURÍDICA", "Capital de giro com prazo até 365 dias - Prefixado"): "Capital de giro até 1 ano (PJ)",
    ("PESSOA JURÍDICA", "Capital de giro com prazo superior a 365 dias - Prefixado"): "Capital de giro acima de 1 ano (PJ)",
    ("PESSOA JURÍDICA", "Desconto de duplicatas - Prefixado"): "Desconto de duplicatas (PJ)",
    ("PESSOA JURÍDICA", "Antecipação de faturas de cartão de crédito - Prefixado"): "Antecipação de fatura de cartão (PJ)",
    ("PESSOA JURÍDICA", "Conta garantida - Prefixado"): "Conta garantida (PJ)",
    ("PESSOA JURÍDICA", "Cheque especial - Prefixado"): "Cheque especial (PJ)",
    ("PESSOA FÍSICA", "Crédito pessoal não consignado - Prefixado"): "Crédito pessoal não consignado (PF)",
    ("PESSOA FÍSICA", "Cartão de crédito - parcelado - Prefixado"): "Cartão de crédito parcelado (PF)",
}


@cache
def cap09() -> dict:
    j = ler("juros")
    ult = j["inicio"].max()
    j["mod"] = [MODS_JUROS.get((s, m)) for s, m in zip(j["segmento"], j["modalidade"])]
    j = j.dropna(subset=["mod"])
    janela = j[j["inicio"] == ult]
    ordem = list(MODS_JUROS.values())
    resumo = janela.groupby("mod")["taxa_mes"].describe(percentiles=[.25, .5, .75]).loc[ordem]
    # CAIXA pelo CNPJ (00.360.305): o nome sozinho também casaria com o "BCO CAIXA GERAL"
    caixa = janela[janela["cnpj8"] == "00360305"].set_index("mod")
    return {"j": j, "ult": ult, "janela": janela, "ordem": ordem, "resumo": resumo, "caixa": caixa,
            "periodo_janela": f"{janela['inicio'].iloc[0]:%d/%m/%Y} a {janela['fim'].iloc[0]:%d/%m/%Y}",
            "mediana_giro": resumo.loc["Capital de giro até 1 ano (PJ)", "50%"],
            "mediana_cheque": resumo.loc["Cheque especial (PJ)", "50%"]}


@cache
def cap10() -> dict:
    from _comum import UF_IBGE
    m = ler("municipio")
    s = ler("scr_pj")
    ult_pix = m["mes"].max()
    ini_pix = ult_pix - pd.DateOffset(months=11)
    ult_scr = s["mes"].max()
    ini_scr = ult_scr - pd.DateOffset(months=11)
    u = m[(m["mes"] >= ini_pix) & (m["estado"] != "NAO INFORMADO")]
    pix = u.groupby(["estado_ibge", "estado"])[["vl_pagadorpj", "vl_recebedorpj"]].sum().reset_index()
    sc = s[s["mes"] >= ini_scr]
    # saldo médio dos 12 meses (estoque), por UF da sede
    cart = sc.groupby(["mes", "uf"], observed=True)["carteira_ativa"].sum().groupby("uf").mean()
    cart_mp = (sc[sc["porte"].isin(["Micro", "Pequeno"])]
                 .groupby(["mes", "uf"], observed=True)["carteira_ativa"].sum().groupby("uf").mean())
    cred = pd.DataFrame({"carteira": cart, "carteira_mp": cart_mp})
    cred["estado_ibge"] = cred.index.map(UF_IBGE)
    cred["sigla"] = cred.index.astype(str)
    d = pix.merge(cred, on="estado_ibge")
    d["razao"] = d["carteira"] / d["vl_pagadorpj"]
    d["razao_mp"] = d["carteira_mp"] / d["vl_pagadorpj"]
    d = d.sort_values("razao")
    return {"ult_pix": ult_pix, "ini_pix": ini_pix, "ult_scr": ult_scr, "ini_scr": ini_scr, "d": d,
            "nac": d["carteira"].sum() / d["vl_pagadorpj"].sum(),
            "baixo": d.head(5), "alto": d.tail(5).iloc[::-1],
            # frase do Resultado (capítulo e página inicial): 3 estados no fundo, 2 no topo
            "menos": d["estado"].head(3).tolist(), "mais": d["estado"].tail(2).iloc[::-1].tolist()}


@cache
def cap11() -> dict:
    mp = ler("meios_pagamento")
    mp = mp[mp["instrumento"] != "TEC"].copy()  # TEC é residual e foi extinta
    mp["valor_real"] = deflacionar(mp)
    q = mp.pivot(index="mes", columns="instrumento", values="quantidade")
    v = mp.pivot(index="mes", columns="instrumento", values="valor_real")
    q12 = q.rolling(12).sum().dropna()
    v12 = v.rolling(12).sum().dropna()
    # Base 2019 (12 meses até dez/2019): antes do Pix e da pandemia. O pico de cada meio cai em
    # datas diferentes e o da TED (mar/2021) foi inflado pela pandemia, por isso não é a base.
    b19 = pd.Timestamp("2019-12-01")
    var19 = lambda df, i: df[i].iloc[-1] / df.loc[b19, i] - 1
    tk = v12 / q12
    return {"q": q, "v": v, "q12": q12, "v12": v12, "ult": q12.index.max(), "base19": b19,
            "var_boleto_q19": var19(q12, "Boleto"), "var_boleto_v19": var19(v12, "Boleto"),
            "var_ted_q19": var19(q12, "TED"), "var_ted_v19": var19(v12, "TED"),
            "tk_ted19": tk.loc[b19, "TED"], "tk_ted": tk["TED"].iloc[-1],
            "tk_boleto19": tk.loc[b19, "Boleto"], "tk_boleto": tk["Boleto"].iloc[-1],
            "pico_boleto": q12["Boleto"].idxmax(),
            "var_boleto_q": q12["Boleto"].iloc[-1] / q12["Boleto"].max() - 1,
            "pico_ted": q12["TED"].idxmax(),
            "var_ted_q": q12["TED"].iloc[-1] / q12["TED"].max() - 1,
            "var_ted_v_pico": v12["TED"].iloc[-1] / v12["TED"].max() - 1}


@cache
def cap12() -> dict:
    from _comum import fraudes
    f = fraudes().set_index("mes")
    tot = transacoes().groupby("mes")[["quantidade", "valor"]].sum()
    f = f.join(tot.rename(columns={"quantidade": "pix_qtd", "valor": "pix_valor"}), how="left")
    ultimo = f.index.max()
    ini12, periodo12 = _janela12(ultimo)
    u12 = f[f.index >= ini12]
    a12 = f[(f.index >= ini12 - pd.DateOffset(years=1)) & (f.index < ini12)]
    return {"f": f, "ultimo": ultimo, "ini12": ini12, "periodo12": periodo12, "u12": u12, "a12": a12,
            "taxa12": u12["Qtdecontestacoesaceitas"].sum() / u12["pix_qtd"].sum() * 1e5,
            "taxa12_ant": a12["Qtdecontestacoesaceitas"].sum() / a12["pix_qtd"].sum() * 1e5,
            "dev12": ((u12["ValorPixdevolvidosintegralmente"] + u12["ValorPixdevolvidosparcialmente"]).sum()
                      / u12["ValorPixcontestadosaceitos"].sum())}
