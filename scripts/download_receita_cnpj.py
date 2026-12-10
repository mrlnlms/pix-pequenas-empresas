"""Baixa os dados abertos do CNPJ (Receita Federal) para data/raw/receita_cnpj/AAAA-MM/.

A Receita publica num compartilhamento Nextcloud público:
  https://arquivos.receitafederal.gov.br/index.php/s/YggdBLfdninEJX9
acessível via WebDAV (usuário = token do compartilhamento, senha vazia).

Baixa só o necessário para os capítulos: Estabelecimentos (situação, CNAE, município),
Empresas (porte), Simples (opção MEI/Simples) e as tabelas de Municípios e CNAEs.
Sócios e demais tabelas não são baixados. Usa a pasta mensal mais recente.
Idempotente: pula arquivos já baixados com o tamanho certo. O servidor limita a vazão por
conexão (~1,5 MB/s), então baixa 6 arquivos em paralelo.

Uso: .venv/bin/python scripts/download_receita_cnpj.py [AAAA-MM]
"""

from __future__ import annotations

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

WEBDAV = "https://arquivos.receitafederal.gov.br/public.php/webdav"
TOKEN = "YggdBLfdninEJX9"
AUTH = (TOKEN, "")
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "receita_cnpj"
PREFIXOS = ("Estabelecimentos", "Empresas", "Simples", "Municipios", "Cnaes")


def listar(caminho: str) -> dict[str, int]:
    """Lista {nome: tamanho_em_bytes} de uma pasta WebDAV (pastas têm tamanho -1)."""
    r = requests.request("PROPFIND", f"{WEBDAV}/{caminho}", auth=AUTH,
                         headers={"Depth": "1"}, timeout=60)
    r.raise_for_status()
    out = {}
    for bloco in re.findall(r"<d:response>(.*?)</d:response>", r.text, re.S):
        href = re.search(r"<d:href>([^<]+)</d:href>", bloco).group(1)
        nome = href.rstrip("/").split("/")[-1]
        tam = re.search(r"<d:getcontentlength>(\d+)", bloco)
        out[nome] = int(tam.group(1)) if tam else -1
    return out


def baixar(caminho: str, destino: Path, tamanho: int) -> None:
    if destino.exists() and destino.stat().st_size == tamanho:
        print(f"  {destino.name}: já baixado", flush=True)
        return
    tmp = destino.with_suffix(".part")
    with requests.get(f"{WEBDAV}/{caminho}", auth=AUTH, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for bloco in r.iter_content(chunk_size=1 << 20):
                f.write(bloco)
    if tmp.stat().st_size != tamanho:
        raise RuntimeError(f"{destino.name}: tamanho {tmp.stat().st_size} != {tamanho}")
    tmp.rename(destino)
    print(f"  {destino.name}: {tamanho / 1e6:,.0f} MB", flush=True)


def baixar_com_retry(caminho: str, destino: Path, tamanho: int, tentativas: int = 3) -> None:
    for i in range(tentativas):
        try:
            return baixar(caminho, destino, tamanho)
        except (requests.RequestException, RuntimeError) as e:
            if i == tentativas - 1:
                raise
            print(f"  {destino.name}: erro ({e!r}), tentando de novo", flush=True)
            time.sleep(10 * (i + 1))


if __name__ == "__main__":
    raiz = listar("")
    meses = sorted(n for n in raiz if re.fullmatch(r"\d{4}-\d{2}", n))
    mes = sys.argv[1] if len(sys.argv) > 1 else meses[-1]
    arquivos = {n: t for n, t in listar(mes).items() if n.startswith(PREFIXOS) and n.endswith(".zip")}
    print(f"Receita CNPJ {mes}: {len(arquivos)} arquivos, {sum(arquivos.values()) / 1e9:.1f} GB", flush=True)
    pasta = RAW / mes
    pasta.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(baixar_com_retry, f"{mes}/{nome}", pasta / nome, tam): nome
                for nome, tam in sorted(arquivos.items(), key=lambda x: -x[1])}
        falhas = []
        for f in as_completed(futs):  # mostra cada falha na hora, sem esperar os arquivos maiores
            if f.exception():
                falhas.append(futs[f])
                print(f"  {futs[f]}: FALHOU ({f.exception()!r})", flush=True)
    if falhas:
        sys.exit(f"Falharam: {', '.join(falhas)}. Rode de novo para completar.")
