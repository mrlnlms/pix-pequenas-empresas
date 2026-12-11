"""Executa o código de um capítulo do livro (analises/NN-*.qmd) e devolve as variáveis dele.

O cruzamento usa números que só existem dentro dos capítulos (não estão em _achados.py). Em vez
de copiar a lógica, roda as células Python do próprio capítulo: o número é o mesmo que o capítulo
mostra. Os gráficos não são exibidos: ficam em ns["_figuras"], pelo rótulo da célula
(`#| label: fig-serie`), para quem quiser reusar a figura do próprio capítulo (apresentacao/).
"""
import os
import re

import matplotlib.pyplot as plt

ANALISES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analises")


def capitulo(n: int) -> dict:
    nome = next(f for f in os.listdir(ANALISES) if f.startswith(f"{n:02d}-") and f.endswith(".qmd"))
    src = open(os.path.join(ANALISES, nome), encoding="utf-8").read()
    mostrar = plt.show
    figuras: dict = {}
    rotulo = [None]

    def guardar(*a, **k):
        # A figura sai do pyplot (não aparece na página de quem chamou), mas o objeto continua
        # utilizável para salvar ou exibir.
        figuras[rotulo[0]] = plt.gcf()
        plt.close("all")

    plt.show = guardar
    ns: dict = {}
    try:
        for celula in re.findall(r"```\{python\}\n(.*?)```", src, flags=re.S):
            m = re.search(r"^#\| label: (\S+)", celula, flags=re.M)
            rotulo[0] = m.group(1) if m else None
            exec(celula, ns)
    finally:
        plt.show = mostrar
        plt.close("all")
    ns["_figuras"] = figuras
    return ns
