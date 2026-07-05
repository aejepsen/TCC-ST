"""
config.py — Configuração central do projeto TCC-ST: Cash Usage Prediction.

Contém:
  - Mapeamento de países (códigos ISO-3166 alpha-3) por bloco geográfico
  - Catálogo completo de indicadores com: código WB, nome, descrição, unidade e fonte
  - Endpoints e parâmetros das APIs (World Bank, BIS, ILO)
  - Período da série temporal (2000–2023)
"""

from dataclasses import dataclass, field
from typing import Dict, List

# =============================================================================
# 1. ESCOPO GEOGRÁFICO
# =============================================================================
# Cada país é referenciado pelo código ISO-3166 alpha-3 (3 letras),
# exigido por todas as APIs utilizadas.

PAISES_AMERICA_DO_SUL: List[str] = [
    "BRA",  # Brasil
    "ARG",  # Argentina
    "CHL",  # Chile
    "COL",  # Colômbia
    "PER",  # Peru
    "URY",  # Uruguai
    "ECU",  # Equador
    "PRY",  # Paraguai
    "BOL",  # Bolívia
    "VEN",  # Venezuela
    "GUY",  # Guiana
    "SUR",  # Suriname
]

PAISES_AMERICA_CENTRAL: List[str] = [
    "PAN",  # Panamá
    "CRI",  # Costa Rica
    "GTM",  # Guatemala
    "SLV",  # El Salvador
    "HND",  # Honduras
    "NIC",  # Nicarágua
    "DOM",  # República Dominicana
]

PAISES_EUROPA_OCEANIA: List[str] = [
    "PRT",  # Portugal
    "ESP",  # Espanha
    "DEU",  # Alemanha
    "AUS",  # Austrália
]

ALL_COUNTRIES: List[str] = (
    PAISES_AMERICA_DO_SUL + PAISES_AMERICA_CENTRAL + PAISES_EUROPA_OCEANIA
)

# Nomes legíveis para os países
COUNTRY_NAMES: Dict[str, str] = {
    "BRA": "Brasil",      "ARG": "Argentina",   "CHL": "Chile",
    "COL": "Colômbia",    "PER": "Peru",         "URY": "Uruguai",
    "ECU": "Equador",     "PRY": "Paraguai",     "BOL": "Bolívia",
    "VEN": "Venezuela",   "GUY": "Guiana",       "SUR": "Suriname",
    "PAN": "Panamá",      "CRI": "Costa Rica",   "GTM": "Guatemala",
    "SLV": "El Salvador", "HND": "Honduras",     "NIC": "Nicarágua",
    "DOM": "Rep. Dominicana",
    "PRT": "Portugal",    "ESP": "Espanha",      "DEU": "Alemanha",
    "AUS": "Austrália",
}

BLOCO_POR_PAIS: Dict[str, str] = {}
for p in PAISES_AMERICA_DO_SUL:
    BLOCO_POR_PAIS[p] = "America do Sul"
for p in PAISES_AMERICA_CENTRAL:
    BLOCO_POR_PAIS[p] = "America Central"
for p in PAISES_EUROPA_OCEANIA:
    BLOCO_POR_PAIS[p] = "Europa & Oceania"

# =============================================================================
# 2. CATÁLOGO DE INDICADORES — World Bank API
# =============================================================================
# Cada indicador é um código do World Bank Data Catalog.
# Documentação: https://data.worldbank.org/indicator

@dataclass
class Indicador:
    """Metadados de um indicador econômico/social."""
    codigo: str                     # Código World Bank (ex: NY.GDP.MKTP.CD)
    nome_curto: str                 # Nome amigável para coluna no DataFrame
    descricao: str                  # O que o indicador mede
    unidade: str                    # Unidade de medida
    fonte_primaria: str             # Quem produz o dado
    categoria: str                  # Macro, Tecnologia, Financeiro, Contextual


INDICADORES: Dict[str, Indicador] = {
    # ── MACRO / ECONÔMICO ──────────────────────────────────────────────
    "NY.GDP.MKTP.CD": Indicador(
        codigo="NY.GDP.MKTP.CD",
        nome_curto="gdp_usd",
        descricao="PIB em dólares americanos correntes. Soma do valor "
                  "adicionado bruto de todos os produtores residentes na "
                  "economia, mais impostos sobre produtos, menos subsídios.",
        unidade="US$ corrente",
        fonte_primaria="World Bank & OECD National Accounts",
        categoria="Macro",
    ),
    "NY.GDP.PCAP.CD": Indicador(
        codigo="NY.GDP.PCAP.CD",
        nome_curto="gdp_per_capita_usd",
        descricao="PIB per capita em dólares correntes. Indicador de "
                  "desenvolvimento econômico individual — relevante porque "
                  "renda mais alta tende a acelerar a transição digital.",
        unidade="US$ corrente",
        fonte_primaria="World Bank & OECD National Accounts",
        categoria="Macro",
    ),
    "BX.KLT.DINV.WD.GD.ZS": Indicador(
        codigo="BX.KLT.DINV.WD.GD.ZS",
        nome_curto="fdi_pct_gdp",
        descricao="Investimento Estrangeiro Direto, entradas líquidas "
                  "(% do PIB). Mede o influxo de capital externo; relevante "
                  "porque IDE em fintechs e infraestrutura digital pode "
                  "acelerar a queda do uso de dinheiro físico.",
        unidade="% do PIB",
        fonte_primaria="IMF — International Financial Statistics",
        categoria="Macro",
    ),
    "SP.POP.TOTL": Indicador(
        codigo="SP.POP.TOTL",
        nome_curto="population",
        descricao="População total residente (meio do ano). Usada para "
                  "normalizar indicadores absolutos e como proxy de tamanho "
                  "de mercado para serviços de transporte de valores.",
        unidade="pessoas",
        fonte_primaria="UN Population Division — World Population Prospects",
        categoria="Macro",
    ),
    # ── TECNOLOGIA (via ITU no World Bank) ─────────────────────────────
    "IT.NET.USER.ZS": Indicador(
        codigo="IT.NET.USER.ZS",
        nome_curto="internet_users_pct",
        descricao="Indivíduos que usaram a Internet nos últimos 3 meses "
                  "(% da população). Principal proxy de penetração digital. "
                  "Países com alta penetração tendem a migrar mais rápido "
                  "para pagamentos eletrônicos.",
        unidade="% da população",
        fonte_primaria="ITU — World Telecommunication/ICT Indicators Database",
        categoria="Tecnologia",
    ),
    "IT.CEL.SETS.P2": Indicador(
        codigo="IT.CEL.SETS.P2",
        nome_curto="mobile_subs_per_100",
        descricao="Assinaturas de telefonia móvel celular por 100 pessoas. "
                  "Proxy de infraestrutura de pagamentos móveis — mercados "
                  "com alta penetração móvel têm base para mobile money e "
                  "Pix/carteiras digitais.",
        unidade="por 100 pessoas",
        fonte_primaria="ITU — World Telecommunication/ICT Indicators Database",
        categoria="Tecnologia",
    ),
    # ── FINANCEIRO ─────────────────────────────────────────────────────
    "FM.LBL.BMNY.CN": Indicador(
        codigo="FM.LBL.BMNY.CN",
        nome_curto="broad_money_pct_gdp",
        descricao="Moeda ampla (broad money) como % do PIB. Inclui moeda "
                  "em circulação, depósitos à vista e quase-moeda. Serve "
                  "como proxy da liquidez total da economia — variações "
                  "podem antecipar mudanças na demanda por dinheiro físico.",
        unidade="% do PIB",
        fonte_primaria="IMF — International Financial Statistics",
        categoria="Financeiro",
    ),
}

# =============================================================================
# 3. API ENDPOINTS
# =============================================================================

# ── World Bank API v2 ─────────────────────────────────────────────────
# Documentação: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392
WB_API_BASE = "https://api.worldbank.org/v2"
WB_COUNTRY_ENDPOINT = f"{WB_API_BASE}/country"
WB_INDICATOR_ENDPOINT = f"{WB_API_BASE}/indicator"
# Formato de requisição:
#   GET {WB_API_BASE}/country/{iso3}/indicator/{codigo}?format=json&per_page=500&date=2000:2023
# Exemplo concreto:
#   GET https://api.worldbank.org/v2/country/BRA/indicator/NY.GDP.MKTP.CD?format=json&per_page=500&date=2000:2023
# Resposta: JSON com array [metadata, data[]], cada registro contém:
#   - countryiso3code: código ISO do país
#   - date: ano da observação
#   - value: valor do indicador (float ou null)
#   - indicator.id: código do indicador

# ── BIS Statistics API (SDMX-JSON) ────────────────────────────────────
# Documentação: https://stats.bis.org/api/v2
BIS_API_BASE = "https://stats.bis.org/api/v2"
# Dataflows disponíveis:
BIS_DATAFLOWS = {
    "cpm":   f"{BIS_API_BASE}/data/dataflow/BIS/WS_CBPOL/1.0",  # Credit to private non-financial sector
    "debt":  f"{BIS_API_BASE}/data/dataflow/BIS/WS_TC/1.0",     # Total credit
    "ppp":   f"{BIS_API_BASE}/data/dataflow/BIS/WS_PPP/1.0",    # Property prices
    "cpmi":  f"{BIS_API_BASE}/data/dataflow/BIS/CPMI/1.0",      # CPMI Red Book — payment stats
}
# Para Moeda em Circulação:
# A série "Currency in circulation" é publicada no Red Book do CPMI.
# Exemplo de endpoint para consulta:
#   GET https://stats.bis.org/api/v2/data/CPMI,1.0/D.AR.D.B0E1.4.N.M/...
# Onde:
#   D     = dimensão "frequência" — D = anual (Annual)
#   AR    = país (ex: BR para Brasil)
#   D     = tipo de ajuste (D = não-ajustado)
#   B0E1  = instrumento "Currency in circulation outside banks"
#   4     = unidade (4 = unidade original)
#   N     = contraparte (N = todas as contrapartes)
#   M     = setor (M = todos os setores)
BIS_DATAFLOW_CPMI = f"{BIS_API_BASE}/data/CPMI,1.0"

# ── ILOStat SDMX API ──────────────────────────────────────────────────
# Documentação: https://ilostat.ilo.org/data/api/
ILO_API_BASE = "https://api.ilo.org/sdmx/data"
ILO_DATAFLOW = "ILO,DF_SDG_0831_SEX_ECO_RT_A"  # SDG 8.3.1: informal employment
# Exemplo de requisição para informalidade:
#   GET {ILO_API_BASE}/ILO,DF_SDG_0831_SEX_ECO_RT_A/1.0/BRA.........?format=json
# A resposta segue padrão SDMX-JSON com dimensões:
#   - REF_AREA: código ISO do país
#   - SEX: sexo (T = total)
#   - TIME_PERIOD: ano
#   - OBS_VALUE: valor percentual da informalidade

# =============================================================================
# 4. PERÍODO DA SÉRIE TEMPORAL
# =============================================================================
ANO_INICIO = 2000
ANO_FIM = 2023
