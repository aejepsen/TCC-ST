# Estratégia de Previsão: Uso de Dinheiro em Espécie (Cash Usage)

## 1. Objetivo do Negócio
Desenvolver um modelo preditivo de uso de dinheiro em espécie para países com atuação global de uma empresa de transporte de valores, visando fundamentar estratégias de **diversificação e resiliência operacional**.

## 2. Escopo Geográfico
O modelo contempla os seguintes blocos:
* **América do Sul:** Brasil, Argentina, Chile, Colômbia, Peru, Uruguai, Equador, Paraguai, Bolívia, Venezuela, Guiana, Suriname.
* **América Central:** Panamá, Costa Rica, Guatemala, El Salvador, Honduras, Nicarágua, República Dominicana.
* **Europa & Oceania:** Portugal, Espanha, Alemanha, Austrália.

## 3. Fontes de Dados Recomendadas
A estratégia de coleta utiliza APIs para garantir a automação e reprodutibilidade:

| Categoria | Fonte Sugerida | Indicadores Principais |
| :--- | :--- | :--- |
| **Macro/Econômico** | Banco Mundial (`wbgapi`) | PIB, IDE (% do PIB), População |
| **Tecnologia** | ITU (via Banco Mundial) | Penetração de Internet, Usuários Móveis |
| **Financeiro (Target)** | BIS (Bank for International Settlements) | Moeda em Circulação (Currency in Circulation) |
| **Contextual** | OIT / Bancos Centrais Locais | Informalidade da economia, Densidade de ATMs |

## 4. Engenharia de Features (Pipeline)
Para garantir a eficácia do modelo (focado em *Random Forest* ou *Gradient Boosting*):
* **Transformação:** Uso de valores relativos (ex: Cash como % do PIB) para permitir comparabilidade entre economias de escalas distintas.
* **Feature Engineering:**
    * **Lags:** Aplicação de defasagens (ex: `PIB_lag1`) para capturar o efeito temporal das variáveis explicativas.
    * **Médias Móveis:** Suavização de séries voláteis (ex: janelas de 3 e 6 meses).
    * **Detecção de Curva em S:** Monitoramento do ponto de inflexão na transição digital.

## 5. Abordagem de Modelagem
* **Problema:** Regressão de Série Temporal Multivariada.
* **Validação:** Uso de `TimeSeriesSplit` (Scikit-Learn) em vez de *train_test_split* aleatório, para evitar vazamento de dados (*data leakage*).
* **Estratégia de Diversificação:** Clusterização de países em categorias:
    1. **Cash-Stable:** Foco em eficiência operacional.
    2. **Transição Acelerada:** Foco em novos serviços (cibersegurança, e-commerce, processamento).
    3. **Cash-Dependent:** Foco em expansão de rede de distribuição.

## 6. Próximos Passos
1. **Consolidação do Master DataFrame:** Unificar fontes via API (`wbgapi` + `pandas_datareader`).
2. **Feature Importance:** Extrair a importância das features do modelo (`feature_importances_`) para identificar os principais *drivers* de queda/crescimento de cada mercado.
3. **Validação de Inflexão:** Ajustar o modelo para detectar mudanças de tendência (ponto de virada do digital).