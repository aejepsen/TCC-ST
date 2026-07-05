# Projeto de Pesquisa

**Universidade de São Paulo · ICMC — MBA em Ciências de Dados**

## Previsão de Uso de Dinheiro em Espécie no Brasil: Modelagem Preditiva de Séries Temporais com Benchmark Internacional (Austrália) para Estratégias de Resiliência Operacional no Transporte de Valores

**Aluno:** Allan Eric Jepsen
**Orientador:** Prof. Dr. Roberto F. Ausas

---

## 1. Justificativa e Importância

A digitalização dos meios de pagamento — cartões, carteiras digitais, transferências instantâneas e moedas digitais de bancos centrais (CBDCs) — alimenta a hipótese recorrente de uma transição rápida e linear rumo a uma economia *cashless*. A evidência empírica internacional, porém, mostra um quadro mais complexo, em três frentes.

Primeiro, Bech et al. (2018), analisando as estatísticas do CPMI/BIS, mostram que, apesar do avanço contínuo dos pagamentos eletrônicos, a razão moeda em circulação/PIB **subiu** na maioria das economias avançadas desde a crise financeira de 2008 — movimento atribuído ao motivo reserva de valor, não ao transacional. Segundo, Jobst e Stix (2017), em amostra cobrindo 96% do PIB mundial, documentam que a circulação agregada de moeda subiu de 6,5% para ~8,5% do PIB entre 2001 e 2014, com variação mediana de +13% em 72 economias — e que modelos-padrão de demanda por moeda (juros e PIB) explicam o fenômeno apenas parcialmente. Crucialmente, os autores estimam que a demanda **transacional** responde por apenas ~15% do numerário em circulação nas economias ricas: a dinâmica agregada é dominada por entesouramento (*hoarding*). Terceiro, Khiaonarong e Humphrey (2019) mostram que medir o uso de dinheiro exige múltiplas métricas (circulação/PIB, saques, consumo menos substitutos), com resultados divergentes entre si, e que o declínio transacional é gradual, associado à demografia.

Essa distinção entre uso transacional e entesouramento deixou de ser acadêmica em 13 de junho de 2023, quando a autoridade concorrencial australiana (ACCC) autorizou a fusão das duas maiores empresas de transporte de valores do país — **Linfox Armaguard e Prosegur Australia** — criando um operador com mais de 90% do mercado. A ACCC reconheceu formalmente que o setor de *cash-in-transit* australiano está em "declínio estrutural pela queda do uso de dinheiro como meio de pagamento", que ambas as empresas operavam com prejuízo e que, sem a fusão, a saída abrupta de uma delas comprometeria o acesso da população ao numerário (ACCC, 2023). O caso australiano materializa o problema de negócio deste projeto: o setor precisa antecipar, com anos de antecedência, o ponto da curva de declínio em que a operação deixa de ser viável em escala competitiva.

O Brasil é o caso de estudo ideal para essa pergunta — e um caso de relevância internacional. O Pix, lançado em novembro de 2020, produziu a adoção de pagamento instantâneo mais rápida já registrada (de zero a mais de 6 bilhões de transações mensais em cinco anos), e o Banco Central do Brasil oferece dados públicos de riqueza incomum: papel-moeda em circulação com frequência mensal desde 2000 (e diária recente), estatísticas diárias de Pix e séries completas de agregados monetários via API SGS. A coleta exploratória deste projeto já produziu um resultado que ilustra a urgência do tema: a razão papel-moeda/PIB brasileira caiu de 5,7% (pico COVID, 2020) para **3,5% em 2025 — cruzando abaixo da Austrália (3,9%)**, o país usado como benchmark de menor uso transacional de cash do mundo (o uso de dinheiro em compras presenciais na Austrália caiu de ~70% em 2007 para ~13% em 2022, segundo o RBA). Em outras palavras: na métrica de entesouramento, o Brasil pós-Pix já é mais "cashless" que o benchmark — o que torna a previsão da trajetória e a comparação estrutural entre os dois países diretamente acionáveis para o setor.

O projeto justifica-se, portanto, por três razões: (i) **acadêmica** — o episódio Pix é um experimento natural de transição digital acelerada ainda pouco explorado quantitativamente na literatura de demanda por moeda; (ii) **aplicada** — o setor de transporte de valores brasileiro precisa do instrumento preditivo que o setor australiano não teve; (iii) **metodológica** — todas as fontes são oficiais, públicas e acessíveis por API (BCB, RBA, Banco Mundial), garantindo reprodutibilidade integral.

## 2. Objetivos

### 2.1 Objetivo Geral

Desenvolver e validar um modelo preditivo, baseado em aprendizado de máquina, da trajetória do uso de dinheiro em espécie no Brasil — medido pelo papel-moeda em circulação relativo ao PIB e por indicadores transacionais —, usando a Austrália como benchmark internacional de estágio avançado de digitalização, para fundamentar estratégias de resiliência operacional no setor de transporte de valores.

### 2.2 Objetivos Específicos

a. **Consolidar base integrada e reprodutível via APIs de bancos centrais**: séries mensais do BCB (SGS: papel-moeda em circulação, base monetária, PIB nominal 12 meses, IPCA; SPI/Olinda: transações Pix diárias) e do RBA (*notes on issue*, saques em ATM, cartões), complementadas por indicadores anuais do Banco Mundial (PIB, inclusão financeira, penetração digital) e comportamentais do Global Findex;

b. **Operacionalizar o uso de dinheiro em duas camadas**, seguindo Khiaonarong e Humphrey (2019) e a distinção transacional/entesouramento de Stix e Jobst (2017): (i) **estoque** — papel-moeda em circulação como % do PIB (mensal); (ii) **fluxo transacional** — saques em ATM e razão Pix/numerário, capturando a demanda que movimenta diretamente a operação de transporte de valores;

c. **Treinar e validar modelos preditivos** da trajetória mensal brasileira — *baseline* de persistência, modelos de *ensemble* (Random Forest, Gradient Boosting) com features defasadas e, dado o corte estrutural do Pix em 2020, atenção explícita à quebra de regime — usando validação temporal (*TimeSeriesSplit*) e métricas MAE, RMSE e R² em janelas sucessivas;

d. **Construir a análise de benchmark Brasil × Austrália**: posicionar o Brasil na curva australiana de declínio do cash transacional, estimar a defasagem temporal entre os dois mercados e projetar cenários (convergência ao padrão australiano vs. tendência própria brasileira), traduzindo os resultados em recomendações de diversificação e dimensionamento operacional — incluindo lições do caso Armaguard-Prosegur sobre consolidação como resposta de resiliência.

## 3. Metodologia

O trabalho adota a metodologia **CRISP-DS** (adaptação cíclica do CRISP-DM), organizada em etapas iterativas já parcialmente implementadas em pipeline versionado (`fetch_bcb_rba.py`, `run_pipeline.py`, `run_feature_engineering.py`).

### 3.1 Entendimento do Negócio e dos Dados

O problema origina-se do setor de transporte de valores: antecipar a trajetória do uso de numerário no Brasil e o momento de inflexões operacionais relevantes, tendo como referência extrema o caso australiano (fusão Armaguard-Prosegur autorizada pela ACCC em 2023 sob tese de declínio estrutural). As fontes, todas oficiais e acessadas por API:

| Categoria | Fonte / API | Séries | Frequência |
|---|---|---|---|
| Alvo (estoque) | BCB — SGS 1788 | Papel-moeda em circulação (R$) | Mensal, 2000– |
| Normalização | BCB — SGS 4382 | PIB nominal acumulado 12 meses | Mensal, 2000– |
| Monetário | BCB — SGS 1786 | Base monetária restrita | Mensal, 2000– |
| Preços | BCB — SGS 433 | IPCA (variação mensal) | Mensal, 2000– |
| Transição digital | BCB — SPI/Olinda | Transações Pix (quantidade e valor) | Diária, nov/2020– |
| Benchmark (estoque) | RBA — Tabela A1 | *Notes on issue* (A$) | Semanal, 2013– |
| Benchmark (fluxo) | RBA — Tabela C4 | Saques em ATM (número e valor) | Mensal, 1994– |
| Benchmark (cartões) | RBA — Tabela C1 | Pagamentos com cartões | Mensal |
| Estrutura anual | Banco Mundial | PIB LCU, renda per capita constante, internet, ATMs, informalidade, inflação | Anual, 2000– |
| Comportamental | Global Findex | Posse de conta, pagamentos em dinheiro | 2011–2021+ |

A coleta exploratória (já executada) validou o acesso a todas as fontes e produziu o painel mensal Brasil × Austrália (318 meses) e o painel anual comparável (2000–2025).

### 3.2 Preparação e Engenharia de Atributos

Consolidação em painel mensal via `pandas`: razão papel-moeda/PIB (alvo de estoque), saques e Pix (fluxo), com defasagens (1, 3, 6, 12 meses), médias móveis, variações interanuais e marcação explícita dos regimes (pré-Pix, COVID, pós-Pix). No painel anual, features estruturais do Banco Mundial (digitalização, informalidade, renda real) complementam a análise de determinantes. A inflação (IPCA mensal; deflator anual) entra como custo de oportunidade de reter numerário, conforme os modelos canônicos de demanda por moeda.

### 3.3 Modelagem

Três componentes complementares:

1. **Previsão da trajetória brasileira** (mensal): *baseline* de persistência e modelos de *ensemble* — Random Forest (Breiman, 2001) e Gradient Boosting (Friedman, 2001), implementados em scikit-learn (Pedregosa et al., 2011) — com validação *TimeSeriesSplit*, prevendo a razão papel-moeda/PIB em horizontes de 6, 12 e 24 meses. A quebra estrutural do Pix é tratada com variáveis de regime e com avaliação separada pré/pós-2020.
2. **Análise de determinantes** (anual): importância de atributos e dependência parcial sobre o painel estrutural, confrontando os *drivers* brasileiros com a literatura (juros/inflação, digitalização, informalidade, demografia).
3. **Benchmark Brasil × Austrália**: alinhamento das curvas de declínio transacional (saques per capita, cash/PIB), estimação da defasagem temporal entre os mercados e projeção de cenários — trajetória própria vs. convergência ao padrão australiano —, com o cenário australiano tratado explicitamente como **hipótese de fronteira**, dado que diferenças estruturais (informalidade ~40% vs. ~10%, juros reais, desigualdade de acesso) tendem a sustentar maior demanda por cash no Brasil.

### 3.4 Avaliação e Interpretação

Desempenho aferido por MAE, RMSE e R² contra o *baseline* de persistência em janelas de validação sucessivas (*backtesting*). A validade do benchmark é testada retrospectivamente: verifica-se se a curva australiana de 2007–2015 teria previsto a de 2016–2023 antes de usá-la como cenário para o Brasil. A previsão (com erro medido) é apresentada separadamente dos cenários (com premissas declaradas).

### 3.5 Reprodutibilidade

Todo o pipeline — coleta via APIs públicas (BCB SGS/Olinda, RBA, Banco Mundial), transformação, treino e avaliação — é versionado e parametrizado (Python + `requirements.txt`), com artefatos persistidos em estrutura padronizada (`data/raw`, `data/processed`, `data/figures`). A reprodução integral requer apenas conexão à internet, sem credenciais.

## 4. Cronograma

| Fase | Atividade | Período (meses) |
|---|---|---|
| Fase 1 | Revisão da literatura, caso Armaguard-Prosegur e entendimento do negócio | 1–2 |
| Fase 2 | Coleta e consolidação BCB + RBA + Banco Mundial via API | 2–3 |
| Fase 3 | Análise exploratória e engenharia de atributos (painéis mensal e anual) | 3–5 |
| Fase 4 | Treinamento e ajuste dos modelos (validação temporal, regimes) | 5–7 |
| Fase 5 | Benchmark Brasil × Austrália, cenários e interpretação | 7–9 |
| Fase 6 | Recomendações estratégicas e redação do TCC | 9–11 |
| Fase 7 | Revisão final, defesa e entrega | 11–12 |

## 5. Resultados e Impactos Esperados

Espera-se entregar: (i) um modelo preditivo validado da razão papel-moeda/PIB brasileira em horizontes de 6 a 24 meses, com erro aferido contra *baseline*; (ii) a decomposição do fenômeno em estoque (entesouramento) e fluxo (transacional), com seus respectivos *drivers*; e (iii) a análise de cenários ancorada no benchmark australiano, incluindo a estimativa de defasagem entre os mercados e as implicações do precedente regulatório da fusão Armaguard-Prosegur para o planejamento de resiliência no Brasil.

Os impactos esperados são: **acadêmico** — primeira quantificação sistemática (em nosso conhecimento) do efeito Pix sobre a demanda por numerário em diálogo com a literatura internacional de *cash demand*; **aplicado** — instrumento de antecipação estratégica para dimensionamento de rede, frota e diversificação no setor de transporte de valores; **metodológico** — pipeline reprodutível baseado exclusivamente em APIs públicas de bancos centrais, replicável para outros países e horizontes.

## 6. Referências

AUSTRALIAN COMPETITION AND CONSUMER COMMISSION (ACCC). *Determination — Application for merger authorisation lodged by Linfox Armaguard Pty Ltd and Prosegur Australia Holdings Pty Ltd* (MA1000022). Canberra: ACCC, 13 jun. 2023.

BANCO CENTRAL DO BRASIL (BCB). *Sistema Gerenciador de Séries Temporais (SGS)* e *Estatísticas do Pix — SPI*. Brasília: BCB. Disponível em: api.bcb.gov.br e olinda.bcb.gov.br.

BANK FOR INTERNATIONAL SETTLEMENTS (BIS). *Statistics on payments and financial market infrastructures (Red Book)*. Committee on Payments and Market Infrastructures (CPMI). Basileia: BIS, 2023.

BECH, M. L.; FARUQUI, U.; OUGAARD, F.; PICILLO, C. Payments are a-changin' but cash still rules. *BIS Quarterly Review*, Basileia, p. 67–80, mar. 2018.

BREIMAN, L. Random Forests. *Machine Learning*, v. 45, n. 1, p. 5–32, 2001.

DEMIRGÜÇ-KUNT, A.; KLAPPER, L.; SINGER, D.; ANSAR, S. *The Global Findex Database 2021*: Financial Inclusion, Digital Payments, and Resilience in the Age of COVID-19. Washington, DC: World Bank, 2022.

FRIEDMAN, J. H. Greedy Function Approximation: A Gradient Boosting Machine. *The Annals of Statistics*, v. 29, n. 5, p. 1189–1232, 2001.

JOBST, C.; STIX, H. *Doomed to Disappear? The Surprising Return of Cash Across Time and Across Countries*. CEPR Discussion Paper No. 12327. Londres: Centre for Economic Policy Research, 2017.

KHIAONARONG, T.; HUMPHREY, D. *Cash Use Across Countries and the Demand for Central Bank Digital Currency*. IMF Working Paper WP/19/46. Washington, DC: International Monetary Fund, 2019.

PEDREGOSA, F. et al. Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, v. 12, p. 2825–2830, 2011.

RESERVE BANK OF AUSTRALIA (RBA). *Statistical Tables* (A1 — Balance Sheet; C1 — Cards; C4 — ATMs) e *Consumer Payments Survey*. Sydney: RBA. Disponível em: rba.gov.au/statistics.

ROGOFF, K. S. *The Curse of Cash*. Princeton: Princeton University Press, 2016.

STIX, H.; JOBST, C. The cash comeback: Evidence and possible explanations. *VoxEU — CEPR Policy Portal*, 29 nov. 2017.
