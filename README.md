# Pix e pequenas empresas

Análises com dados abertos do Banco Central, da Receita Federal e do IBGE sobre o mercado do
Pix Parcelado PJ: quantas pequenas empresas existem, quanto e quando pagam via Pix, quanto custa
o crédito que elas usam hoje e como evoluem as fraudes.

**Versão online:** https://mrlnlms.github.io/pix-pequenas-empresas/

## Página inicial

A página inicial segue esta ordem:

1. **Apresentação**: para que serve o estudo.
2. **Dados e método**: fontes combinadas, período, deflação e comparação com a série Geografia do
   Pix (FGV Cemif).
3. **Perguntas & Principais achados**: as doze perguntas, cada uma com link para o capítulo e o
   achado principal logo abaixo. Em seguida, num bloco fechado, as hipóteses para a pesquisa com
   usuários.
4. **Fontes**: detalhes e período de cada fonte, num bloco fechado.
5. **Limites gerais**: num bloco fechado.

Os números dos achados vêm de `analises/_achados.py`, o mesmo código que os capítulos usam.

## Perguntas

| Bloco | Capítulos |
|---|---|
| Escala | 1. Universo de MEIs e pequenas empresas · 2. Empresas pagando via Pix · 3. Valor típico de um Pix · 4. Onde as empresas pagam mais do que recebem |
| Momento | 5. Ritmo de adoção do Pix entre empresas · 6. Sazonalidade · 7. Destino e finalidade · 8. Pix entre contas do mesmo titular |
| Competição | 9. Preço do crédito · 10. Onde há movimento e pouco crédito · 11. Pix contra boleto e TED · 12. Fraudes e contestações |

Cada capítulo segue o padrão: o título é a pergunta; abaixo, o resultado em uma frase, um bloco
de abas com os gráficos e os dados, e um segundo bloco de abas com a interpretação, como foi
calculado (e a comparação com a FGV, quando houver) e os limites de análise.

## Fontes

| Origem | Conjunto |
|---|---|
| Banco Central | Pix Dados Abertos (transações por município, estatísticas de transações, CNAE e porte do recebedor, fraudes) |
| Banco Central | Taxas de juros por instituição, SCR.data, estatísticas de meios de pagamento, IPCA (SGS 433) |
| Receita Federal | Dados abertos do CNPJ (empresas, estabelecimentos, Simples/MEI) |
| IBGE | Estimativas de população por município, malhas territoriais |

Detalhes de cada fonte, período usado e limites gerais estão na página inicial do estudo.

## Como reproduzir

Requer Python 3 e [Quarto](https://quarto.org) (testado com 1.8).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**1. Baixar os dados crus para `data/raw/`.** Os scripts só baixam o que falta, então podem ser
rodados de novo para completar um download interrompido ou pegar meses novos.

```bash
.venv/bin/python scripts/download_ipca.py
.venv/bin/python scripts/download_ibge.py
.venv/bin/python scripts/download_bcb_pix.py
.venv/bin/python scripts/download_bcb_juros.py
.venv/bin/python scripts/download_bcb_scr.py                # ~1,1 GB
.venv/bin/python scripts/download_bcb_meios_pagamento.py
.venv/bin/python scripts/download_receita_cnpj.py           # ~6,8 GB; aceita o mês: [AAAA-MM]
```

**2. Preparar as tabelas em `data/processed/`.** A ordem importa: `prepare_receita_cnpj.py` usa
os nomes de município gerados por `prepare_bcb_pix.py`.

```bash
.venv/bin/python scripts/prepare_bcb_pix.py                 # Pix, fraudes e IPCA
.venv/bin/python scripts/prepare_ibge.py
.venv/bin/python scripts/prepare_bcb_credito.py             # SCR e juros
.venv/bin/python scripts/prepare_bcb_meios_pagamento.py
.venv/bin/python scripts/prepare_receita_cnpj.py            # depois de prepare_bcb_pix
```

**3. Renderizar o estudo em `_book/`.** Os capítulos só leem `data/processed/`, nunca chamam as
APIs.

```bash
QUARTO_PYTHON=.venv/bin/python quarto render
```

Os dados não estão no repositório. O download completo ocupa cerca de 8,5 GB, quase todo do
CNPJ da Receita e do SCR.data. O servidor da Receita limita a velocidade por conexão (o script
baixa 6 arquivos em paralelo), então esse download demora.

**4. Publicar no GitHub Pages.** O site é gerado localmente e enviado para a branch `gh-pages`:

```bash
QUARTO_PYTHON=.venv/bin/python quarto publish gh-pages --no-prompt
```

## Estrutura

```
_quarto.yml            configuração do Quarto
index.qmd              página inicial (ordem acima)
analises/NN-tema.qmd   um capítulo por pergunta
analises/_comum.py     funções de leitura, formatação e gráficos usadas pelos capítulos
analises/_achados.py   números principais de cada capítulo, usados também na página inicial
scripts/download_*.py  baixam para data/raw/
scripts/prepare_*.py   geram data/processed/*.parquet
```

## Limites

Os dados abertos quase nunca isolam o MEI como pagador: as tabelas de transações tratam
"empresa" como um bloco só. Os números descrevem pequenas empresas e PJ no Pix como contexto.
Valor movimentado não é renda nem caixa.
