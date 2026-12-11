"""Executa o código de um capítulo do livro (analises/NN-*.qmd) e devolve as variáveis dele.

O cruzamento usa números que só existem dentro dos capítulos (não estão em _achados.py). Em vez
de copiar a lógica, roda as células Python do próprio capítulo: o número é o mesmo que o capítulo
mostra. Os gráficos do capítulo são descartados.
"""
import os
import re

import matplotlib.pyplot as plt

ANALISES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analises")


def capitulo(n: int) -> dict:
    nome = next(f for f in os.listdir(ANALISES) if f.startswith(f"{n:02d}-") and f.endswith(".qmd"))
    src = open(os.path.join(ANALISES, nome), encoding="utf-8").read()
    mostrar = plt.show
    plt.show = lambda *a, **k: plt.close("all")
    ns: dict = {}
    try:
        for celula in re.findall(r"```\{python\}\n(.*?)```", src, flags=re.S):
            exec(celula, ns)
    finally:
        plt.show = mostrar
        plt.close("all")
    return ns
