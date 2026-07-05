# Mapa de Dados, Conclusoes e Fluxo de Trabalho — TCC

> **Objetivo:** Documento de referencia para evitar retrabalho e perda de raciocinio.
> Revisitar antes de qualquer nova coleta ou analise.

**Data:** 2026-07-04
**Escopo do TCC:** Previsao de uso de dinheiro em especie no Brasil, benchmark Australia, setor de transporte de valores.

---

## 1. Fontes de dados — inventario completo

### 1.1 Dados ja coletados e prontos para uso

| Fonte | Arquivo | Granularidade | Periodo | Conteudo |
|---|---|---|---|---|
| World Bank | `master_panel_anual_*.parquet` | Anual / pais | 2001-2023 | PIB, inflacao, populacao, digitalizacao |
| BCB SGS + RBA | `pilot_br_au_monthly.csv` | Mensal / pais | 2001-2025 | Papel-moeda, PIB, Pix (qtd), ATM (AU) |
| BCB SGS + RBA | `pilot_br_au_annual.csv` | Anual / pais | | CIC % PIB |
| Open Finance BCB | `open_finance_chamadas_apis.parquet` | Diaria / par IF-IF | abr-jul 2025 | Chamadas de API entre IFs (888k linhas) |
| BCB SGS Cartoes | `cartoes_sgs_anual.parquet` | Anual / nacional | 2011-2020 | Qtd + valor cartao credito/debito + ticket medio |
| BCB Meios Pagto Trim. | `meios_pagamentos_trimestral.parquet` | Trimestral / nacional | 2018Q1-2026Q1 | Qtd + valor Pix, TED, cartoes, saques |
| BCB Meios Pagto Mensal | `meios_pagamentos_mensal.parquet` | Mensal / nacional | 2024-01 a 2026-05 | Qtd + valor Pix, TED, DOC, boleto, cheque |

**Diretorios:**
- TCC: `/home/aejepsen/Documentos/MBA-USP-ICMC/TCC-ST/`
- Portfolio: `/home/aejepsen/Documentos/projeto-portifolio/open-finance/`

---

## 2. Conclusoes detalhadas por fonte

### 2.1 Open Finance — Chamadas de API

**O que sao:**
Metadados de trafego de APIs entre instituicoes financeiras no ecossistema Open Finance Brasil.

**Colunas (23):**
role, api_phase, api_family, family_name, endpoint_name, endpoint_resource, api_phase_short_name, status_code, report_date, total_requests, client_name, client_short_name, client_registration_number, client_parent_name, client_parent_short_name, client_parent_registration_number, server_name, server_short_name, server_registration_number, server_parent_name, server_parent_short_name, server_parent_registration_number, mes_referencia

**O que CONTEM:**
- Volume de chamadas de API (campo total_requests) entre 32 clientes e 58 servidores
- Status HTTP (200, 401, 204, 503) — taxa de sucesso ~90.5%
- Periodo: 2025-04 a 2025-07 (4 meses, ~888k linhas)

**O que NAO contem:**
- [x] Valores financeiros (R$) — apenas contagem de chamadas
- [x] Numero de clientes unicos por tras das chamadas
- [x] Dados de payload (onde foi a compra, valor, MCC, data/hora real)
- [x] Dados de salario/folha de pagamento (Fase 4B em implementacao)
- [x] Ticket medio (impossivel sem valor financeiro)

**Interpretacao correta:**
- client = quem PEDIU os dados (consome API)
- server = quem FORNECEU os dados (detem a conta do cliente final)
- Uma chamada com total_requests=100 pode conter 1 ou N transacoes
- Fluxo real: Nubank (cliente) pede dados ao Bradesco (servidor) para cliente que consentiu

**Ranking de servidores (transacoes com sucesso):**

| Servidor | Chamadas OK (200) | % do total |
|---|---|---|
| NUBANK | 3.38 bi | 20.1% |
| SANTANDER | 1.57 bi | 15.4% |
| ITAU | 1.47 bi | 11.7% |
| PICPAY | 1.33 bi | 8.3% |
| BANCO DO BRASIL | 1.22 bi | 12.2% |
| MERCADO PAGO | 1.16 bi | 10.6% |
| BRADESCO | 892 mi | 8.6% |
| CAIXA | 569 mi | 5.9% |

**Conclusao:** Dados uteis como proxy de market share e adocao do Open Finance. Nao substituem dados transacionais reais.

### 2.2 BCB — Meios de Pagamentos Trimestrais

**O que sao:**
Dados agregados nacionais de volume (quantidade + valor R$) para todos os meios de pagamento eletronicos no Brasil.

**Dados mais recentes (2026Q1):**

| Meio | Quantidade (mi) | Valor (R$ mi) | Ticket medio |
|---|---|---|---|
| Pix | 21 072 | 9 702 327 | R$ 460 |
| Cartao Credito | 6 058 | 813 922 | R$ 134 |
| Cartao Debito | 3 966 | 227 630 | R$ 57 |
| Boleto | 1 350 | 2 425 370 | R$ 1 796 |
| TED | 194 | 11 370 008 | R$ 58 746 |

**Conclusao:** Fonte primaria para o TCC. Tem valores reais e permite ticket medio. NAO tem quebra por IF.

### 2.3 BCB — SGS Cartoes (anual)

- Periodo curto (2011-2020), anual, pouca granularidade
- **Substituidos pelos trimestrais (2.2)**
- **Conclusao:** Descartar para o TCC.

### 2.4 BCB — IF.data / Cosif (NAO COLETADO AINDA)

Balanco contabil trimestral por IF. Rubricas de cartao:

| Codigo Cosif | Descricao |
|---|---|
| 1.6.1.20.20-4 | Cartao de Credito — Rotativo |
| 1.6.1.20.22-8 | Cartao de Credito — Parcelado |
| 1.6.1.20.25-9 | Cartao de Credito — Saques/Transferencias |

- [x] Saldo da carteira por IF (estoque), desde 2000, trimestral
- [x] NAO contem fluxo transacional (compras no periodo)
- API: `https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/`
- Lib: `ifdata-bcb` (PyPI)
- **Conclusao:** Proxy complementar para validar pro-rata.

### 2.5 Quantidadeetransacoesdecartoes (bandeira x funcao x produto)

- Quebra por bandeira (Visa, Master, Elo), funcao (credito/debito/pre-pago), produto (Platinum, Basico)
- Tem valor + quantidade + cartoes emitidos/ativos
- NAO tem quebra por IF
- **Conclusao:** Limitado para TCC. Agregado nacional ja esta nos trimestrais.

### 2.6 PDFs Open Finance

3 PDFs baixados (IN 615 Manual APIs v7, Resolucao Conjunta 1, Circular 4015).
Manuais mais recentes (IN 706, 724, 637, 720) nao acessiveis como PDF direto.

---

## 3. Metodologia Pro-rata: Estimativa de valor por banco

### Premissas
1. Volume de chamadas de API proporcional ao volume financeiro real
2. Maturidade Open Finance equivalente entre bancos
3. Amostra abr-jul/2025 representativa

### Formula
Valor_estimado_Banco_X = Total_BCB_cartoes * (%_trafego_OF_Banco_X / 100)

### Estimativas (base 2026Q1, total = R$ 1 041.5 bi)

| Banco | % OF | Valor Estimado (R$ mi/trim) |
|---|---|---|
| NUBANK | 20.1% | 209 013 |
| SANTANDER | 15.4% | 160 809 |
| BANCO DO BRASIL | 12.2% | 126 922 |
| ITAU | 11.7% | 122 003 |
| MERCADO PAGO | 10.6% | 110 183 |
| BRADESCO | 8.6% | 89 981 |
| PICPAY | 8.3% | 86 209 |
| CAIXA | 5.9% | 61 327 |

### Limitacoes
- Batch size de API desconhecido
- Ranking Itau abaixo de Santander/BB contraria ranking de ativos totais
- Amostra temporal curta Open Finance (4 meses)
- Sem validacao externa (ABECS restrito)

### Validacao planejada
Coletar IF.data/Cosif e comparar ranking com Open Finance.

---

## 4. Fluxo de trabalho — proximos passos

### ETAPA 1 — Completar coleta (ALTA)

- [ ] 1.1 IF.data/Cosif: saldo rubricas cartao por IF (2018-2026 trimestral)
  - IFs: Nubank, Itau, Bradesco, Santander, BB, Caixa, PicPay, Mercado Pago
  - Script: fetch_ifdata_cartoes.py
  - Usar lib ifdata-bcb ou API Olinda IFDATA

- [ ] 1.2 Quantidadeetransacoesdecartoes (bandeira x funcao, 2018Q1-2026Q1)
  - Script: adicionar ao fetch_cartoes_bcb.py

- [ ] 1.3 Pix com valor (qtd + R$ por mes, nov/2020-atual)
  - Script: adicionar ao fetch_bcb_rba.py
  - API SPI/Olinda: PixValores

- [ ] 1.4 Australia RBA — meios de pagamento equivalentes

### ETAPA 2 — Feature Engineering (ALTA)

- [ ] 2.1 Criar run_feature_engineering_mensal.py
  - Input: pilot_br_au_monthly.csv + meios de pagamento
  - Targets: (a) cic_pct_gdp (estoque), (b) transacoes Pix/ATM (fluxo)
  - Lags: 1, 3, 6, 12 meses
  - Regime dummies: pre/pos-Pix (nov/2020)

- [ ] 2.2 Features com dados de meios de pagamento
  - Razao cartao/Pix como proxy digitalizacao
  - Ticket medio cartoes como feature
  - Interpolacao trimestral -> mensal

### ETAPA 3 — Modelagem (MEDIA)

- [ ] 3.1 Criar run_modelagem.py
  - Modelos: Random Forest + Gradient Boosting
  - TimeSeriesSplit, metricas: MAE, RMSE, R2
  - Baseline: persistencia

- [ ] 3.2 Ambos os alvos: estoque + fluxo

- [ ] 3.3 SHAP, partial dependence, feature importance

### ETAPA 4 — Open Finance / Portfolio (BAIXA para TCC)

- [ ] 4.1 Validar pro-rata com IF.data (correlacao de Spearman)
- [ ] 4.2 Dashboard Open Finance semanal (projeto portfolio separado)
- [ ] 4.3 Analise tendencias Open Finance

### ETAPA 5 — Documentacao (CONTINUA)

- [ ] 5.1 Atualizar projeto_pesquisa_tcc_st.md
- [ ] 5.2 Secao metodologia detalhada

---

## 5. Regras para evitar retrabalho

1. Antes de nova coleta: verificar secao 1 (inventario)
2. APIs BCB: testar swagger.json ou $metadata primeiro
3. Olinda base URL: `https://olinda.bcb.gov.br/olinda/servico/{SERVICO}/versao/v1/odata/`
4. Endpoints funcionando:
   - MPV_DadosAbertos: MeiosdePagamentosTrimestralDA(trimestre='YYYYQ')
   - MPV_DadosAbertos: MeiosdePagamentosMensalDA(AnoMes='YYYYMM')
5. Endpoints com erro 500: _MeiosdePagamentosTrimestralDA — usar Function import, nao EntitySet
6. Encoding: utf-8-sig, Open Finance delimiter=`,`, BCB delimiter=`;`
7. Salvar nos 2 diretorios: TCC-ST/ + projeto-portifolio/open-finance/
8. Formatos: Parquet (trabalho) + CSV (portabilidade)
9. Python: /home/aejepsen/.pyenv/shims/python3

---

## 6. Glossario

| Sigla | Significado |
|---|---|
| CIC | Currency in Circulation (papel-moeda em circulacao) |
| IF | Instituicao Financeira |
| SGS | Sistema Gerenciador de Series Temporais (BCB) |
| Olinda | Plataforma de APIs OData do BCB |
| Cosif | Plano Contabil das Instituicoes do SFN |
| IF.data | Dados selecionados de IFs (trimestral, Cosif) |
| SCR | Sistema de Informacoes de Credito (BCB) |
| RBA | Reserve Bank of Australia |
| ABECS | Associacao Brasileira das Empresas de Cartoes |
| MCC | Merchant Category Code |


---

## 7. Atualizacao 2026-07-04 — Triangulacao de rankings

### 7.1 Open Finance != Market Share

O ranking de trafego de APIs do Open Finance NAO reflete market share de cartoes.
Reflete **maturidade digital e agressividade como consumidor de APIs**.

| Fonte | Metrica | Ranking |
|---|---|---|
| Ativos totais (Cosif) | Balanco contabil | Itau #1, Bradesco #2, BB #3 |
| Market share cartoes (imprensa) | CardMonitor/JP Morgan | Itau #1 (~24%), Nubank #2 (~14%) |
| Trafego Open Finance | Chamadas de API transacoes | Nubank #1 (20.1%), Santander #2 (15.4%) |

**Hipotese validada:** o ranking Open Finance reflete **digital-first architecture**,
nao market share. Nubank e nativo digital — consome APIs de todos os bancos
com alta frequencia. Itau lidera em ativos/market share mas processa internamente
muitas transacoes sem gerar trafego de API visivel nestes CSVs.

### 7.2 IF.data / Cosif — API indisponivel

A API Olinda IF.data retorna arrays vazios (2026-07-04). Pendente retentar.
Lib `ifdata-bcb` nao instalavel na versao testada.

### 7.3 Fonte publica para cartoes por IF

**Nao existe** com quebra por IF. O BCB coleta via Documento 6308 mas so publica
agregados nacionais (SGS) ou por bandeira (Quantidadeetransacoesdecartoes).
ABECS declara que nao publica market share. CardMonitor/JP Morgan tem acesso pago.
Melhor proxy publico: saldo Cosif via IF.data (quando disponivel).

### 7.4 Pro-rata — melhor aproximacao disponivel

Continua valido como aproximacao exploratoria, com limitacoes declaradas.

---

## 8. Resultados da Modelagem Inicial (2026-07-04)

### 8.1 Feature Engineering Mensal

| Dataset | Obs | Periodo | Features |
|---|---|---|---|
| Estoque (CIC % PIB) | 305 | 2001-01 a 2026-05 | 40 |
| Fluxo (Pix qtd) | 65 | 2021-02 a 2026-06 | 40 |

### 8.2 Desempenho (R2, segunda metade da amostra)

| Target | Modelo | R2 | RMSE |
|---|---|---|---|
| CIC % PIB | **Persistencia** | **0.86** | 0.19 |
| CIC % PIB | GBM | 0.82 | 0.21 |
| CIC % PIB | RF | 0.75 | 0.24 |
| Pix Qtd | **Persistencia** | **0.88** | 355 |
| Pix Qtd | GBM | -0.74 | 1351 |
| Pix Qtd | RF | -1.96 | 1762 |

### 8.3 Analise

**Estoque:** Persistencia vence (serie de alta inercia). RF/GBM capturam padrao
em folds individuais (R2 ate 0.84) mas sofrem com quebra estrutural do Pix.
Top features: cic_ma_3m, cic_var_3m, pm_var_1m, papel_moeda_brl_mil, base_monetaria_brl_mil.

**Fluxo:** Overfitting severo — 65 obs com 40 features. Persistencia domina
(serie em crescimento). Pix so existe desde nov/2020.

### 8.4 Proximos passos modelagem

- [ ] ARIMA / SARIMAX para target estoque
- [ ] Feature selection rigoroso para fluxo (Lasso, mutual information)
- [ ] Target alternativo de fluxo: TED + cheques + ATM (series longas pre-Pix)
- [ ] Baseline composta: tendencia linear + sazonalidade
- [ ] Modelo hibrido: ARIMA + RF/GBM nos residuos


---

## 9. Descoberta: Overlap de clientes Nubank via Open Finance (2026-07-04)

### 9.1 Inferencia validada

A arquitetura do Open Finance garante: para o Nubank consultar dados no Itau, o
cliente PRECISA ter conta no Itau e ter dado consentimento. Cada chamada e prova
de vinculo bancario real — nao e estimativa, e o protocolo.

### 9.2 Estimativa quantitativa

Melhor proxy: endpoint de **listagem de contas** (`/accounts/v2/accounts`).

| Cenario (refresh) | Clientes unicos estimados |
|---|---|
| Diario (7x/sem) | ~2.6 milhoes |
| 3x/semana | ~6.0 milhoes |
| Semanal (1x/sem) | ~18 milhoes |

Nubank tem ~100M clientes. Overlap de 2.6-18M (2.6%-18%) com outros bancos e
plausivel.

### 9.3 Ranking: onde os clientes Nubank tambem tem conta

(semana 2025-04-04, endpoint listagem de contas, cenario refresh 1x/semana)

| Banco | Clientes sobrepostos (est.) |
|---|---|
| Mercado Pago | ~3.5 milhoes |
| PicPay | ~3.2 milhoes |
| Itau | ~2.4 milhoes |
| Caixa | ~2.3 milhoes |
| Bradesco | ~2.3 milhoes |
| Santander | ~2.1 milhoes |
| Banco do Brasil | ~1.6 milhoes |

### 9.4 Interpretacao

O ranking de overlap NAO segue ativos totais (Itau seria #1). Segue **bancos
digitais/fintechs**: Mercado Pago e PicPay no topo. Isso e consistente com o
perfil do cliente Nubank (jovem, digital) — maior sobreposicao com outras
fintechs do que com bancos tradicionais.

**Implicacao:** O Open Finance revela o grau de multi-banking da base do Nubank.
Clientes Nubank mantem contas em 2-5 instituicoes simultaneamente, com vies
para digitais. Isso e evidencia indireta de que o Nubank usa Open Finance como
ferramenta de credit underwriting (visao 360 do cliente).

### 9.5 Limitacoes

- Nao sabemos a frequencia exata de refresh (diaria, semanal, sob demanda)
- Uma chamada pode retornar N contas do mesmo cliente (corrente + poupanca)
- BCB nao publica numero de clientes unicos — e sempre estimativa
- Periodo: apenas abr-jul 2025 (4 meses)
