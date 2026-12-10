# Pix e pequenas empresas: análises possíveis com dados abertos

Dec 10, 2026 · @Marlon

Estudo sobre o mercado do Pix Parcelado PJ: o que dados públicos do Banco Central e da Receita Federal mostram sobre pequenas empresas no Pix, com o MEI pagador como lente.

## Perguntas que esta frente responde

As perguntas se agrupam em três temas que a pesquisa com usuários não alcança: a escala, o momento e a competição.

**Escala**

1. Quantos MEIs e pequenas empresas ativas existem, onde estão e em que setores?
2. Quantas empresas pagam via Pix por mês, quanto movimentam e com que frequência?
3. Qual o valor típico de um Pix por porte e setor? Caberia no produto PF?
4. Onde as empresas pagam mais do que recebem via Pix?

**Momento**

5. O Pix entre empresas ainda cresce ou estabilizou?
6. Há meses previsíveis de pico de pagamento por empresas?
7. Quanto do Pix das empresas vai para outras empresas, e com que finalidade?
8. Quanto dinheiro circula entre contas do mesmo titular, sinal de mistura entre pessoa e empresa?

**Competição**

9. Quanto custam as alternativas de crédito da pequena empresa (capital de giro, cheque especial PJ, cartão PJ), por banco?
10. Onde as empresas movimentam muito e tomam pouco crédito?
11. O Pix entre empresas cresce à custa do boleto e da TED?
12. Como evoluem contestações e fraudes no Pix?

## Análises

Cada linha responde a uma pergunta da seção anterior pelo mesmo número.

| # | Análise | Dados | O que agrega ao projeto | Limite |
| --- | --- | --- | --- | --- |
| 1 | Universo de MEIs e pequenas empresas | CNPJ da Receita (situação ativa, MEI, porte, CNAE, município) | O universo por trás de qualquer percentual da pesquisa; mapa por estado e setor | Não diz quem é cliente CAIXA |
| 2 | Empresas pagando via Pix | BC, Pix por município (lado PJ) + Receita | Fatia das empresas que já paga com Pix, por estado e município | MEI misturado com as demais empresas |
| 3 | Valor típico do Pix | BC, setor e porte do recebedor | Mostra se o pagamento típico cabe no produto PF ou pede produto próprio | Valor de quem recebe, não de quem paga |
| 4 | Pressão de caixa | BC, Pix por município (pago × recebido por PJ) | Mapa de onde o produto faria mais sentido | Pix é só parte do caixa |
| 5 | Ritmo de adoção | BC, transações por perfil, desde 2020 | Entrar cedo ou disputar um hábito consolidado | Só Brasil e região |
| 6 | Sazonalidade | BC, séries mensais do lado PJ | Calendário de quando o aperto tende a aparecer | Dado mensal: sem dia de vencimento |
| 7 | Destino e finalidade | BC, transações por perfil | Diz se pagar fornecedor é o uso dominante | Sem recorte de porte |
| 8 | Mistura de pessoa e empresa | BC, setor e porte (mesma titularidade, MEI) | Indício agregado da fronteira borrada | Depende da definição de "mesma titularidade"; MEI só como recebedor |
| 9 | Preço das alternativas | BC, taxas de juros por modalidade e banco | Faixa de preço com que o produto competiria | A confirmar se o Pix parcelado aparece como modalidade |
| 10 | Demanda sem crédito | BC, Pix por município + crédito a empresas | Lacuna de oferta: demanda não atendida | Cruzamento só por estado |
| 11 | Substituição de meios | BC, estatísticas de meios de pagamento | Revela o concorrente implícito: o boleto a prazo | Fonte ainda não conferida |
| 12 | Risco | BC, fraudes no Pix | Antecipa a objeção de risco da área de Crédito | Sem recorte PJ |

## O que os dados abertos não dizem

Os dados abertos quase nunca isolam o MEI como pagador: as tabelas de transações tratam "empresa" como um bloco só, e o recorte MEI existe apenas do lado de quem recebe. Por isso esta frente fala de pequenas empresas e PJ no Pix como contexto, não como dado do público da pesquisa.

- **Uso do Pix parcelado PF por titulares de MEI:** só dados internos dos bancos respondem.
- **Canal (app, internet banking, gerenciador PJ):** o BC informa a forma de iniciar o Pix (chave, QR code), não o canal.
- **Motivo e momento individual do aperto:** só questionário e entrevistas.
- **Valor movimentado não é renda nem caixa:** o mesmo dinheiro pode circular várias vezes.

## Como executar

A execução roda localmente com o Claude Code, num projeto Quarto em Python, separando download, preparo e análise. Cada pergunta vira um capítulo `.qmd` que lê dados já preparados, para renderizar rápido e reproduzir do zero.

1. **Download** (`scripts/download_*.py`): baixa mês a mês da API do BC e os arquivos da Receita para `data/raw/`, sem transformar. Reexecutar só baixa o que falta.
2. **Preparo** (`scripts/prepare_*.py`): limpa, junta e grava tabelas prontas em `data/processed/` (Parquet).
3. **Análise** (`analises/NN-tema.qmd`): um capítulo por pergunta, com a pergunta no topo, o resultado em uma frase, o gráfico e os limites.
4. **Relatório** (`quarto render`): livro HTML com todos os capítulos, para circular no time.

Ordem sugerida, da mais barata à mais trabalhosa: perguntas 5, 6, 7 e 12 (tabelas nacionais pequenas); 2, 4 e 3 (tabela por município, lado PJ); 9 e 10 (outras bases do BC); 1 e 11 (base de CNPJ, pesada, e fonte a confirmar).

## Fontes

- [Catálogo Pix do Banco Central](https://dadosabertos.bcb.gov.br/dataset/pix): tabelas, colunas e API, conferidas em 10/12/2026
- [Dados abertos de Pix (BCB) e população (IBGE): o que existe e onde achar](https://claude.ai/artifact/5jpy6975A7WFHHmdtwComU): registro detalhado das fontes
- [Geografia do Pix, FGV Cemif](https://eaesp.fgv.br/node/13938): estudos anteriores com recortes regionais e participação de PJ
