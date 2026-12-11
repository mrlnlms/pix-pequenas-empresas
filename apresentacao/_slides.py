"""Base comum às páginas da apresentação.

Cada página faz `from _slides import *`. Os números e as constantes vêm do relatório consolidado
(consolidado/_setup.py, que por sua vez usa analises/_achados.py e o código dos capítulos): a
apresentação não recalcula nada. As figuras do livro vêm do próprio capítulo
(capitulo(n)["_figuras"], ver cruzamento/_capitulos.py); as adaptadas partem do código do
consolidado. Toda figura é exportada em figuras/ como PNG e SVG, para montar os slides no Figma.
"""
import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_AQUI, "..", "consolidado"))
import matplotlib as mpl
from IPython.display import display
from _setup import *  # noqa: F401,F403  (números, constantes, cores e capitulo())
from _comum import AMARELO  # o consolidado não usa o amarelo da paleta

# No SVG, o texto continua texto: dá para editar rótulos no Figma.
mpl.rcParams["svg.fonttype"] = "none"

FIGURAS = os.path.join(_AQUI, "figuras")
os.makedirs(FIGURAS, exist_ok=True)


def exportar(fig, nome):
    """Salva a figura em figuras/<nome>.png e .svg e a mostra na página."""
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(FIGURAS, f"{nome}.{ext}"), dpi=200, bbox_inches="tight",
                    facecolor="white")
    plt.close(fig)
    display(fig)


# Benchmark do time (dez/2026), transcrito do material "[BEOPF] PIX Parcelado PJ-bench" (docs/,
# fora do git). None = "—" (não registrado). oferece: "sim", "parceiras" (só vendas ou lojas
# parceiras) ou "nao". As contagens dos slides saem daqui, sem supor os "—".
BENCH = [
    dict(nome="BB", oferece="parceiras", cartao=False, habilitar="sim", menu_pix=False,
         so_ato="parceiras", vende="Sim, com BB Pay"),
    dict(nome="Itaú", oferece="sim", cartao=True, habilitar="nao", menu_pix=False, so_ato=True,
         vende="Sim (Rede), depende do banco do cliente"),
    dict(nome="Bradesco", oferece="nao", cartao=False, habilitar=None, menu_pix=None, so_ato=None,
         vende="Sim (Cielo), depende do banco do cliente"),
    dict(nome="Santander", oferece="nao", cartao=False, habilitar=None, menu_pix=None, so_ato=None,
         vende="Sim (Getnet), depende do banco do cliente"),
    dict(nome="Nubank", oferece="sim", cartao=True, habilitar="nao", menu_pix=False, so_ato=True,
         vende="Sim, com Pix Cobrança"),
    dict(nome="Inter", oferece="sim", cartao=True, habilitar="nao", menu_pix=False, so_ato=True,
         vende="Sim, depende do banco do cliente"),
    dict(nome="PagBank", oferece="sim", cartao=True, habilitar="nao", menu_pix=False, so_ato=True,
         vende="Sim (PagBank), depende do banco do cliente"),
    dict(nome="BTG", oferece="sim", cartao=True, habilitar=None, menu_pix=False, so_ato=True,
         vende="Sim (BTG Pay), depende do banco do cliente"),
    dict(nome="Mercado Pago", oferece="sim", cartao=True, habilitar=None, menu_pix=True, so_ato=True,
         vende="Sim (Mercado Pago), depende do banco do cliente"),
    dict(nome="InfinitePay", oferece="sim", cartao=False, habilitar=None, menu_pix=True, so_ato=True,
         vende="Sim, depende do banco do cliente"),
]
BENCH_OFERTA = [b for b in BENCH if b["oferece"] != "nao"]  # inclui o BB (só lojas parceiras)
