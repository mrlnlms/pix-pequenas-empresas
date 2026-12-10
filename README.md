# Pix e pequenas empresas

Análises com dados abertos do Banco Central, da Receita Federal e do IBGE sobre o mercado do
Pix Parcelado PJ: quantas pequenas empresas existem, quanto e quando pagam via Pix, quanto custa
o crédito que elas usam hoje e como evoluem as fraudes.

**Versão online:** https://mrlnlms.github.io/pix-pequenas-empresas/

## Perguntas

| Bloco | Capítulos |
|---|---|
| Tamanho do terreno | 1. Universo de MEIs e pequenas empresas · 2. Empresas pagando via Pix · 3. Valor típico de um Pix · 4. Onde as empresas pagam mais do que recebem |
| Momento | 5. Ritmo de adoção do Pix entre empresas · 6. Sazonalidade · 7. Destino e finalidade · 8. Pix entre contas do mesmo titular |
| Competição | 9. Preço do crédito · 10. Onde há movimento e pouco crédito · 11. Pix contra boleto e TED · 12. Fraudes e contestações |

Cada capítulo abre com a pergunta, o resultado em uma frase, o gráfico e os limites.

## Fontes

| Origem | Conjunto |
|---|---|
| Banco Central | Pix Dados Abertos (transações por município, estatísticas de transações, CNAE e porte do recebedor, fraudes) |
| Banco Central | Taxas de juros por instituição, SCR.data, estatísticas de meios de pagamento, IPCA (SGS 433) |
| Receita Federal | Dados abertos do CNPJ (empresas, estabelecimentos, Simples/MEI) |
| IBGE | Estimativas de população por município, malhas territoriais |

Detalhes de cada fonte, período usado e limites gerais estão na apresentação do estudo.

## Como reproduzir

Requer Python 3 e [Quarto](https://quarto.org) (testado com 1.8).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 1. Baixar os dados crus para data/raw/ (só baixa o que falta)
for s in scripts/download_*.py; do .venv/bin/python "$s"; done

# 2. Preparar as tabelas em data/processed/
for s in scripts/prepare_*.py; do .venv/bin/python "$s"; done

# 3. Renderizar o estudo em _book/
quarto render
```

Os dados não estão no repositório. O download completo ocupa cerca de 8,5 GB, quase todo do
CNPJ da Receita (~6,8 GB) e do SCR.data (~1,1 GB). O servidor da Receita limita a velocidade, então
esse download demora.

## Estrutura

```
_quarto.yml            configuração do Quarto
index.qmd              apresentação, perguntas, fontes e limites gerais
analises/NN-tema.qmd   um capítulo por pergunta
analises/_comum.py     funções de leitura, formatação e gráficos usadas pelos capítulos
scripts/download_*.py  baixam para data/raw/
scripts/prepare_*.py   geram data/processed/*.parquet
```

## Limites

Os dados abertos quase nunca isolam o MEI como pagador: as tabelas de transações tratam
"empresa" como um bloco só. Os números descrevem pequenas empresas e PJ no Pix como contexto.
Valor movimentado não é renda nem caixa.
