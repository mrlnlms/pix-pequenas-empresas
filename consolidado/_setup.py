"""Cálculos e constantes comuns às páginas do relatório consolidado.

Cada página faz `from _setup import *`. Os números vêm das mesmas funções do livro
(analises/_achados.py) e do código dos próprios capítulos (cruzamento/_capitulos.py); os fatos
da desk research e das fontes externas ficam como constantes, com a origem ao lado.
"""
import sys
import textwrap
import os
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_AQUI, "..", "analises"))
sys.path.insert(0, os.path.join(_AQUI, "..", "cruzamento"))
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd
from _achados import PARCELAR_PIX, cap01, cap02, cap03, cap06, cap07, cap09, cap11, cap12
from _comum import (fmt_mes, fmt_num, fmt_pct, eixo_anos, rotular_fins, AZUL, LARANJA, CINZA,
                    VERDE_AGUA, VERMELHO, TEXTO, TEXTO_2, MESES_PT, ORDEM_PORTE)
from _capitulos import capitulo  # roda o código do próprio capítulo (cruzamento/_capitulos.py)

a1, a2, a3, a6, a7 = cap01(), cap02(), cap03(), cap06(), cap07()
a9, a11, a12 = cap09(), cap11(), cap12()
c3, c7, c8, c9, c12 = capitulo(3), capitulo(7), capitulo(8), capitulo(9), capitulo(12)

# Fatos da desk research (desk/desk-research.qmd), consultas de 10 e 11/12/2026
NUBANK_PJ_TETO = 15_000      # teto do Pix no crédito na conta Nu Empresas, por ciclo de fatura
PAGALEVE_TAXA = 2.5          # BB + Pagaleve para PJ: "a partir de 2,5% ao mês"
DAS_MEI = (82.05, 87.05)     # DAS-MEI 2026

# Fontes externas trazidas pelo material do time (discovery/discovery.qmd), verificadas em 11/12/2026
SEBRAE_CONTA_PESSOAL = 0.61                          # Sebrae, Hábitos Financeiros 2025
SEBRAE_PIX_FORN = {"MEI": 0.59, "ME": 0.46, "EPP": 0.38}  # Sebrae: Pix é o meio preferido p/ fornecedor
QIVE_BOLETO, QIVE_PIX = 0.7296, 0.0203               # Qive: pagamentos B2B por NF-e, jan-ago/2026


def titulo_fig(fig, texto):
    fig.suptitle(textwrap.fill(texto, 72), x=0.01, ha="left", fontsize=12, fontweight="bold",
                 color=TEXTO)


def mostrar(fig):
    fig.tight_layout()
    plt.show()


d7 = a7["dest12_sh"]["vllanliq"]
tk = a3["tk_porte"]["De empresas"].reindex(ORDEM_PORTE)
tk_setor = c3["tk_setor"]["De empresas"]
pa = a6["pa"]
desvio_max = (pa - 1).abs().max()
topo, topo2 = a6["topo"], a6["topo2"]
rs, cx = a9["resumo"], a9["caixa"]
med = lambda m: rs.loc[m, "50%"]
GIRO, CONTA_G, CHEQUE = "Capital de giro até 1 ano (PJ)", "Conta garantida (PJ)", "Cheque especial (PJ)"
PESSOAL, CARTAO = "Crédito pessoal não consignado (PF)", "Cartão de crédito parcelado (PF)"
forma = c7["forma_sh"]
digitado = forma.loc["MANU", "vllanliq"] + forma.loc["DICT", "vllanliq"]
porte_b2b = c7["por_porte_sh"]
cart_micro = c9["cart_sh"].loc["Cartão de crédito", "Micro"]
lim_micro = c9["cart_sh"].loc["Cheque especial e conta garantida", "Micro"]
inad = c9["inad"]
q12, b19, ult11 = a11["q12"], a11["base19"], a11["ult"]
ind = q12.loc[b19:, ["Boleto", "TED", "Cheque"]] / q12.loc[b19, ["Boleto", "TED", "Cheque"]] * 100
b2p_dez = capitulo(6)["p_mes"].loc[12, "Pessoas (B2P)"]
