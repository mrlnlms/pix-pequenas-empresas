# Pix e pequenas empresas — análises com dados abertos

## Contexto

Estudo com dados públicos sobre o mercado de um Pix parcelado para empresas (crédito em que a
empresa pagadora parcela e quem recebe vê um Pix comum), com o MEI e as pequenas empresas no papel
de pagador. Traz o contexto que pesquisa com usuários não alcança — tamanho do terreno, momento e
competição.

Regra de interpretação: os dados abertos quase nunca isolam o MEI como pagador. Falar sempre em
"pequenas empresas / PJ no Pix" como contexto, nunca como dado do MEI pagador.

## Perguntas (cada uma vira um capítulo)

Tamanho do terreno
1. Quantos MEIs e pequenas empresas ativas existem, onde e em que setores? (Receita/CNPJ)
2. Quantas empresas pagam via Pix por mês, quanto e com que frequência, por UF e município? (BC por município, lado PJ + Receita)
3. Qual o valor típico de um Pix por porte e setor? (BC CnaePorteRecebedor)
4. Onde as empresas pagam mais do que recebem via Pix? (BC por município: VL_PagadorPJ × VL_RecebedorPJ)

Momento
5. O Pix entre empresas ainda cresce ou estabilizou? (BC EstatisticasTransacoesPix, desde 2020)
6. Há meses previsíveis de pico de pagamento por empresas? (séries mensais do lado PJ)
7. Quanto do Pix das empresas vai para outras empresas, e com que finalidade? (EstatisticasTransacoesPix)
8. Quanto circula entre contas do mesmo titular? (CnaePorteRecebedor: mesmatit, mei)

Competição
9. Quanto custam capital de giro, cheque especial PJ e cartão PJ, por banco? (BC, taxas de juros por modalidade e instituição — localizar a fonte)
10. Onde as empresas movimentam muito e tomam pouco crédito? (Pix por UF + crédito a empresas por UF — localizar a fonte)
11. O Pix entre empresas cresce à custa do boleto e da TED? (BC, estatísticas de meios de pagamento — localizar a fonte)
12. Como evoluem contestações e fraudes no Pix? (EstatisticasFraudesPix)

Ordem de execução: 5, 6, 7, 12 → 2, 4, 3, 8 → 9, 10 → 1, 11.

## Fontes

### Banco Central — API Pix Dados Abertos (OData)

Raiz: `https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/`
Estrutura completa: raiz + `$metadata`. Catálogo: https://dadosabertos.bcb.gov.br/dataset/pix

Tabelas são funções com parâmetro de mês (`AAAAMM`). `$skip` não funciona: baixar mês a mês, com
`$top` alto e `$filter=AnoMes eq AAAAMM` (sem o filtro, a API já devolveu o mês errado). Descartar
o mês corrente (parcial). Atenção ao nome do parâmetro: `DataBase` em TransacoesPixPorMunicipio,
`Database` nas demais.

| Função | Parâmetro | Colunas |
|---|---|---|
| TransacoesPixPorMunicipio | DataBase | AnoMes, Municipio_Ibge, Municipio, Estado_Ibge, Estado, Sigla_Regiao, Regiao; VL_/QT_/QT_PES_ × PagadorPF, PagadorPJ, RecebedorPF, RecebedorPJ |
| EstatisticasTransacoesPix | Database | AnoMes, PAG_PFPJ, REC_PFPJ, PAG_REGIAO, REC_REGIAO, PAG_IDADE, REC_IDADE, FORMAINICIACAO, NATUREZA, FINALIDADE, VALOR, QUANTIDADE |
| CnaePorteRecebedor | Database | AnoMes, tipopessoa, formainic, finalidade, porte, mei, cnssecao, mesmatit, naturezarel, qtpagador, qtrecebedor, qtlanliq, vllanliq, vlcompra, vldinespec |
| EstatisticasFraudesPix | Database | contestações, devoluções MED, bloqueios cautelares (ver $metadata) |
| ChavesPix | Data | Data, ISPB, Nome, NaturezaUsuario, TipoChave, qtdChaves, Segmento |

Exemplo:
```
https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/odata/TransacoesPixPorMunicipio(DataBase=@DataBase)?@DataBase='202610'&$filter=AnoMes eq 202610&$top=10000&$format=json
```

Antes de interpretar `mesmatit`, `mei`, `porte`, `naturezarel` e `vldinespec`, ler a documentação
do catálogo e registrar a definição no capítulo correspondente. `mei` e `porte` descrevem o RECEBEDOR.

IPCA (deflator): `https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2019`

### IBGE
População estimada por município (agregado 6579, variável 9324):
`https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2026/variaveis/9324?localidades=N6[all]`

### Receita Federal
Dados abertos do CNPJ (arquivos grandes, em partes): empresas, estabelecimentos (situação, CNAE,
município — o código de município da Receita NÃO é o do IBGE, precisa de tabela de conversão) e
Simples/MEI. Baixar só o necessário e filtrar para situação ativa.

### Referência anterior
- FGV Cemif, "Geografia do Pix": https://eaesp.fgv.br/node/13938 — comparar resultados quando houver sobreposição.
- github.com/alvarofrancomartins/analise-pix-regioes e github.com/francossian/pix-hexmap-brazil — usam só o lado RecebedorPF.

## Estrutura do projeto

```
_quarto.yml            # projeto book, saída HTML
index.qmd              # objetivo, perguntas, limites gerais
analises/NN-tema.qmd   # um capítulo por pergunta
scripts/download_*.py  # baixa para data/raw/, idempotente (só baixa o que falta)
scripts/prepare_*.py   # gera data/processed/*.parquet
data/raw/              # dados crus, sem transformação (fora do git)
data/processed/        # parquet prontos para os capítulos (fora do git)
```

Python com pandas (ou polars), requests, pyarrow, matplotlib/plotnine. Capítulos só leem
`data/processed/`, nunca chamam API.

## Convenções de análise

- Taxas por razão de somas (soma do numerador / soma do denominador), nunca média de taxas.
- Denominador combina com o lado: pessoas para PF, empresas para PJ.
- Valores ao longo do tempo: deflacionar pelo IPCA. Comparações num mesmo mês: nominal.
- Sazonalidade: comparar com o mesmo mês do ano anterior; dezembro tem pico.
- Valor movimentado não é renda nem caixa; dizer isso onde couber.
- Cada capítulo abre com: a pergunta, o resultado em uma frase com número, o gráfico, os limites.
- Texto em português do Brasil.

## Primeira tarefa

1. Criar a estrutura e o `_quarto.yml`.
2. Baixar EstatisticasTransacoesPix e EstatisticasFraudesPix de nov/2020 até o último mês completo.
3. Escrever os capítulos 5, 6, 7 e 12 e renderizar.
4. Parar e mostrar os resultados antes de seguir para a tabela por município.
