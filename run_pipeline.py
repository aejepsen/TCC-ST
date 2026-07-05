"""
Pipeline de coleta de dados — TODOS dados reais via World Bank API.
BIS, IMF, e ILO estão inacessíveis deste ambiente de rede.
Indicadores equivalentes são coletados do World Bank (que republica dados do IMF, ILO, ITU, UN).
"""
import os, json, time
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List

import pandas as pd
import numpy as np
import requests
import wbgapi as wb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

pd.set_option('display.max_columns', 30)
pd.set_option('display.width', 200)
pd.set_option('display.max_rows', 50)

# =============================================================================
# CONFIGURAÇÃO
# =============================================================================
PAISES_AMERICA_DO_SUL  = ["BRA","ARG","CHL","COL","PER","URY","ECU","PRY","BOL","VEN","GUY","SUR"]
PAISES_AMERICA_CENTRAL = ["PAN","CRI","GTM","SLV","HND","NIC","DOM"]
PAISES_EUROPA_OCEANIA  = ["PRT","ESP","DEU","AUS"]

# Excluídos do estudo por qualidade dos dados de preços:
#   ARG — CPI não publicado pelo World Bank em ~2007-2016 (intervenção no INDEC)
#   VEN — séries interrompidas em 2016 (hiperinflação)
#   SUR — lacunas de CPI e inflação >50% recente
PAISES_EXCLUIDOS = ["ARG", "VEN", "SUR"]

# Escopo: "piloto" (somente Brasil, para validar a metodologia)
#         "completo" (20 países = 23 - excluídos)
# Controlável por variável de ambiente: TCC_ESCOPO=completo python3 run_pipeline.py
ESCOPO = os.environ.get("TCC_ESCOPO", "piloto")
PAISES_PILOTO = ["BRA"]

if ESCOPO == "piloto":
    ALL_COUNTRIES = PAISES_PILOTO
else:
    ALL_COUNTRIES = [p for p in (PAISES_AMERICA_DO_SUL + PAISES_AMERICA_CENTRAL
                                 + PAISES_EUROPA_OCEANIA) if p not in PAISES_EXCLUIDOS]

print(f"ESCOPO: {ESCOPO} — {len(ALL_COUNTRIES)} país(es)")

COUNTRY_NAMES = {
    "BRA":"Brasil","ARG":"Argentina","CHL":"Chile","COL":"Colômbia",
    "PER":"Peru","URY":"Uruguai","ECU":"Equador","PRY":"Paraguai",
    "BOL":"Bolívia","VEN":"Venezuela","GUY":"Guiana","SUR":"Suriname",
    "PAN":"Panamá","CRI":"Costa Rica","GTM":"Guatemala",
    "SLV":"El Salvador","HND":"Honduras","NIC":"Nicarágua","DOM":"Rep. Dominicana",
    "PRT":"Portugal","ESP":"Espanha","DEU":"Alemanha","AUS":"Austrália",
}

BLOCO_POR_PAIS = {}
for p in PAISES_AMERICA_DO_SUL:   BLOCO_POR_PAIS[p] = "America do Sul"
for p in PAISES_AMERICA_CENTRAL: BLOCO_POR_PAIS[p] = "America Central"
for p in PAISES_EUROPA_OCEANIA:  BLOCO_POR_PAIS[p] = "Europa & Oceania"

@dataclass
class Indicador:
    codigo: str
    nome_curto: str
    descricao: str
    unidade: str
    fonte_primaria: str
    categoria: str

# 11 indicadores — todos validados contra a API World Bank
INDICADORES: Dict[str, Indicador] = {
    # ── MACRO (4) ──────────────────────────────────────────────────
    "NY.GDP.MKTP.CD": Indicador("NY.GDP.MKTP.CD", "gdp_usd",
        "PIB em US$ correntes. Soma do valor adicionado bruto de todos os "
        "produtores residentes, mais impostos sobre produtos, menos subsídios.",
        "US$ corrente", "World Bank & OECD National Accounts", "Macro"),
    "NY.GDP.PCAP.KD": Indicador("NY.GDP.PCAP.KD", "gdp_per_capita_usd",
        "PIB per capita em US$ constantes de 2015. Proxy de nível de "
        "desenvolvimento — renda mais alta acelera transição para pagamentos "
        "digitais. Dólar constante evita que inflação americana e oscilações "
        "cambiais contaminem a série (vs. NY.GDP.PCAP.CD em US$ correntes).",
        "US$ constante 2015", "World Bank & OECD National Accounts", "Macro"),
    "BX.KLT.DINV.WD.GD.ZS": Indicador("BX.KLT.DINV.WD.GD.ZS", "fdi_pct_gdp",
        "Investimento Estrangeiro Direto, entradas líquidas (% do PIB). "
        "IDE em fintechs e infra digital pode acelerar a queda do dinheiro físico.",
        "% do PIB", "IMF — IFS (via World Bank)", "Macro"),
    "SP.POP.TOTL": Indicador("SP.POP.TOTL", "population",
        "População total residente (meio do ano). Usada para normalizar "
        "indicadores absolutos e como proxy de tamanho de mercado.",
        "pessoas", "UN Population Division (via World Bank)", "Macro"),
    # ── TECNOLOGIA (2) ─────────────────────────────────────────────
    "IT.NET.USER.ZS": Indicador("IT.NET.USER.ZS", "internet_users_pct",
        "Indivíduos que usaram a Internet nos últimos 3 meses (% da população). "
        "Principal proxy de penetração digital — países com alta penetração "
        "tendem a migrar mais rápido para pagamentos eletrônicos.",
        "% da população", "ITU — ICT Indicators (via World Bank)", "Tecnologia"),
    "IT.CEL.SETS.P2": Indicador("IT.CEL.SETS.P2", "mobile_subs_per_100",
        "Assinaturas de telefonia móvel celular por 100 pessoas. Proxy de "
        "infraestrutura para mobile money e carteiras digitais (Pix, etc).",
        "por 100 pessoas", "ITU — ICT Indicators (via World Bank)", "Tecnologia"),
    # ── MONETÁRIO (1) ──────────────────────────────────────────────
    # CORREÇÃO: antes usava-se FM.LBL.BMNY.CN (broad money em moeda local
    # corrente, valor ABSOLUTO) rotulado como % do PIB — o que contaminava o
    # alvo com inflação e escala da economia. FM.LBL.BMNY.GD.ZS é o indicador
    # correto, já expresso como percentual do PIB.
    "FM.LBL.BMNY.GD.ZS": Indicador("FM.LBL.BMNY.GD.ZS", "broad_money_pct_gdp",
        "Broad money (% do PIB). Inclui moeda em circulação, depósitos à vista, "
        "depósitos a prazo e quase-moeda. Proxy da liquidez total da economia — "
        "variações podem antecipar mudanças na demanda por dinheiro físico. "
        "Dado original do IMF IFS, republicado pelo World Bank.",
        "% do PIB", "IMF — IFS (via World Bank)", "Monetario"),
    # ── PREÇOS (2) ─────────────────────────────────────────────────
    "FP.CPI.TOTL.ZG": Indicador("FP.CPI.TOTL.ZG", "inflation_cpi_pct",
        "Inflação ao consumidor, anual (%). Custo de oportunidade de reter "
        "dinheiro físico — determinante canônico da demanda por moeda "
        "(Jobst & Stix, 2017). Lacunas conhecidas: ARG (~2007-2016) e VEN (>2016).",
        "% a.a.", "IMF — IFS (via World Bank)", "Precos"),
    "NY.GDP.DEFL.KD.ZG": Indicador("NY.GDP.DEFL.KD.ZG", "inflation_deflator_pct",
        "Inflação pelo deflator do PIB, anual (%). Cobertura completa 2000-2023 "
        "para todos os países do escopo — usado para preencher lacunas do CPI.",
        "% a.a.", "World Bank National Accounts", "Precos"),
    # ── INFORMALIDADE (1) ──────────────────────────────────────────
    "SL.EMP.VULN.ZS": Indicador("SL.EMP.VULN.ZS", "vulnerable_employment_pct",
        "Emprego vulnerável (% do emprego total). Trabalhadores familiares "
        "não-remunerados e trabalhadores por conta própria como proporção do "
        "emprego total. Proxy de informalidade: alta vulnerabilidade correlaciona "
        "com economia informal e preferência por dinheiro físico. "
        "Dado original da ILO, republicado pelo World Bank.",
        "% do emprego total", "ILO (via World Bank)", "Informalidade"),
    # ── INFRAESTRUTURA FINANCEIRA (1) ──────────────────────────────
    "FB.ATM.TOTL.P5": Indicador("FB.ATM.TOTL.P5", "atms_per_100k_adults",
        "ATMs por 100.000 adultos. Infraestrutura física de distribuição de "
        "dinheiro — mais ATMs indica maior dependência de cash. "
        "Dado original do IMF Financial Access Survey, republicado pelo World Bank.",
        "por 100k adultos", "IMF — FAS (via World Bank)", "Infraestrutura"),
    # ── DESENVOLVIMENTO (2) ────────────────────────────────────────
    "NY.GNS.ICTR.ZS": Indicador("NY.GNS.ICTR.ZS", "gross_savings_pct_gdp",
        "Poupança bruta (% do PIB). Alta taxa de poupança pode estar associada "
        "à preferência por reserva de valor — relevante para entender canais de "
        "substituição do dinheiro físico por ativos financeiros.",
        "% do PIB", "World Bank & OECD National Accounts", "Macro"),
    "NE.CON.PRVT.ZS": Indicador("NE.CON.PRVT.ZS", "final_consumption_pct_gdp",
        "Despesa de consumo final das famílias (% do PIB). Alta proporção de "
        "consumo no PIB está associada a economias com mais transações de varejo "
        "— e potencialmente mais uso de dinheiro físico.",
        "% do PIB", "World Bank & OECD National Accounts", "Macro"),
}

ANO_INICIO, ANO_FIM = 2000, 2023

print(f"Países: {len(ALL_COUNTRIES)} | Indicadores: {len(INDICADORES)} | Período: {ANO_INICIO}–{ANO_FIM}")

# =============================================================================
# COLETA WORLD BANK
# =============================================================================
print("\n" + "=" * 70)
print("✅ COLETA: World Bank API — TODOS os indicadores (dados reais)")
print("   Fonte: api.worldbank.org/v2 — republica dados do IMF, ILO, ITU, UN")
print("=" * 70)

frames = []
erros = []
for codigo in list(INDICADORES.keys()):
    ind = INDICADORES[codigo]
    print(f"\n  [{ind.categoria}] {ind.nome_curto} ({codigo})")
    try:
        df_wb = wb.data.DataFrame(
            series=codigo, economy=ALL_COUNTRIES,
            time=range(ANO_INICIO, ANO_FIM + 1), skipBlanks=True)
        if df_wb.empty:
            print(f"    ⚠ Nenhum dado retornado")
            continue
        df_wb = df_wb.reset_index()
        df_long = df_wb.melt(id_vars=["economy"], var_name="year", value_name=ind.nome_curto)
        df_long["year"] = df_long["year"].astype(str).str.replace("YR","").astype(int)
        df_long.rename(columns={"economy":"iso3"}, inplace=True)
        # NÃO adicionar country/bloco aqui — serão adicionados após o concat
        df_long.set_index(["iso3","year"], inplace=True)
        frames.append(df_long[[ind.nome_curto]])
        nao_nulos = df_long[ind.nome_curto].notna().sum()
        n_paises = df_long[ind.nome_curto].notna().groupby("iso3").any().sum()
        print(f"    ✓ {nao_nulos} obs em {n_paises} países — {ind.fonte_primaria}")
    except Exception as e:
        print(f"    ✗ Erro: {e}")
        erros.append((codigo, str(e)))

if not frames:
    raise RuntimeError(f"Nenhum indicador retornou dados. Erros: {erros}")

master = pd.concat(frames, axis=1).reset_index()

# Adicionar colunas descritivas APÓS o concat (evita problemas de índice)
master["country"] = master["iso3"].map(COUNTRY_NAMES)
master["bloco"]   = master["iso3"].map(BLOCO_POR_PAIS)

# Inflação combinada: CPI como medida principal, deflator do PIB nas lacunas
if "inflation_cpi_pct" in master.columns and "inflation_deflator_pct" in master.columns:
    master["inflation_pct"] = master["inflation_cpi_pct"].fillna(master["inflation_deflator_pct"])
    n_cpi = master["inflation_cpi_pct"].notna().sum()
    n_comb = master["inflation_pct"].notna().sum()
    print(f"✓ inflation_pct combinada: {n_cpi} obs via CPI, {n_comb - n_cpi} preenchidas via deflator")

# Reordenar colunas
cols_meta = ["iso3","country","bloco","year"]
cols_data = [c for c in master.columns if c not in cols_meta]
master = master[cols_meta + cols_data]

print(f"\n✓ Master DataFrame: {master.shape[0]} linhas × {master.shape[1]} colunas")
if erros:
    print(f"⚠ {len(erros)} indicadores com erro: {[e[0] for e in erros]}")

# =============================================================================
# NOTA SOBRE APIs INDISPONÍVEIS
# =============================================================================
print("\n" + "=" * 70)
print("⚠️  APIs EXTERNAS INDISPONÍVEIS neste ambiente de rede")
print("=" * 70)
print("""
  BIS CPMI (stats.bis.org):       HTTP 406/500 — API rejeita todos os formatos
  IMF IFS (dataservices.imf.org):  DNS não resolve — hostname inacessível
  ILOStat (api.ilo.org):           DNS não resolve — hostname inacessível

  Dados equivalentes foram coletados DO WORLD BANK (que republica IMF, ILO, ITU):
  • broad_money_pct_gdp = liquidez total % PIB (IMF IFS via World Bank)
  • vulnerable_employment_pct = proxy de informalidade (ILO via World Bank)
  • atms_per_100k_adults = infraestrutura de cash (IMF FAS via World Bank)

  Em um ambiente com acesso completo, recomenda-se adicionar:
  • BIS CPMI: currency in circulation (target principal do modelo)
  • IMF IFS: monetary base / narrow money em moeda local
  • ILOStat: informal employment SDG 8.3.1 (dado mais preciso que vulnerable employment)
""")

# =============================================================================
# RELATÓRIO DE QUALIDADE
# =============================================================================
print("\n" + "=" * 70)
print("RELATÓRIO DE QUALIDADE — DADOS REAIS")
print("=" * 70)
print(f"\nTotal de observações (país-ano): {len(master)}")
print(f"Países únicos: {master['iso3'].nunique()}")
print(f"Período: {master['year'].min()}–{master['year'].max()}")

print("\nCompletude por coluna (% de valores não-nulos):")
print("-" * 75)
completude = {}
for col in master.columns:
    if col in cols_meta:
        continue
    pct = master[col].notna().mean() * 100
    bar = "█" * int(pct/5) + "░" * (20 - int(pct/5))
    completude[col] = pct
    n_p = master.loc[master[col].notna(), "iso3"].nunique()
    ind = INDICADORES.get(next((k for k,v in INDICADORES.items() if v.nome_curto==col), ""))
    fonte = ind.fonte_primaria if ind else "?"
    print(f"  {col:<30s} {bar} {pct:5.1f}% ({n_p:2d}/{len(ALL_COUNTRIES)} países) — {fonte}")

print("\nObservações por bloco:")
print(master.groupby("bloco").size().to_string())

print("\nPaíses por bloco:")
for bloco in sorted(master["bloco"].unique()):
    paises = sorted(master[master["bloco"]==bloco]["country"].unique())
    print(f"  {bloco} ({len(paises)}): {', '.join(paises)}")

# Diagnóstico de lacunas
print("\n⚠️  DIAGNÓSTICO DE LACUNAS (NaN = país/ano sem dado na fonte original):")
for col in master.columns:
    if col in cols_meta:
        continue
    missing = master[master[col].isna()]
    if len(missing) > 0:
        paises_sem = sorted(missing["country"].unique())
        print(f"\n  {col}: {len(missing)} valores ausentes em {len(paises_sem)} países")
        for p in paises_sem:
            anos_p = sorted(missing[missing["country"]==p]["year"].unique())
            range_str = f"{anos_p[0]}–{anos_p[-1]}" if len(anos_p)>3 else str(anos_p)
            print(f"    - {p}: {range_str}")

# =============================================================================
# EXPORTAÇÃO
# =============================================================================
print("\n" + "=" * 70)
print("EXPORTAÇÃO")
print("=" * 70)

os.makedirs("data/raw", exist_ok=True)
ts = datetime.now().strftime("%Y%m%d_%H%M%S")

csv_path    = f"data/raw/master_cash_usage_{ts}.csv"
parquet_path = f"data/raw/master_cash_usage_{ts}.parquet"
latest_csv  = "data/raw/master_cash_usage_latest.csv"

master.to_csv(csv_path, index=False, encoding="utf-8")
master.to_parquet(parquet_path, index=False, compression="snappy")
master.to_csv(latest_csv, index=False, encoding="utf-8")

print(f"✓ CSV:     {csv_path}")
print(f"✓ Parquet: {parquet_path}")
print(f"✓ Latest:  {latest_csv}")

# =============================================================================
# GRÁFICO DE COMPLETUDE
# =============================================================================
df_comp = pd.DataFrame([
    {"Feature": k, "Completude (%)": v} for k,v in completude.items()
]).sort_values("Completude (%)", ascending=True)

fig, ax = plt.subplots(figsize=(10, 6))
colors = ["#2ecc71" if v > 80 else "#f39c12" if v > 40 else "#e74c3c"
          for v in df_comp["Completude (%)"]]
bars = ax.barh(df_comp["Feature"], df_comp["Completude (%)"], color=colors, edgecolor="white")
ax.set_xlabel("Completude (%)", fontsize=12)
ax.set_title("Qualidade dos Dados REAIS — World Bank API", fontsize=14, fontweight="bold")
ax.set_xlim(0, 108)
for i, (_, row) in enumerate(df_comp.iterrows()):
    ax.text(row["Completude (%)"] + 1, i, f"{row['Completude (%)']:.0f}%",
            va="center", fontsize=9, fontweight="bold")
plt.tight_layout()
plt.savefig("data/raw/completude_features.png", dpi=150, bbox_inches="tight")
print(f"✓ Gráfico: data/raw/completude_features.png")

# =============================================================================
# AMOSTRA
# =============================================================================
print("\n" + "=" * 70)
print("AMOSTRA DO MASTER DATAFRAME (ordenado por bloco, país, ano)")
print("=" * 70)
amostra = master.sort_values(["bloco","country","year"]).head(20)
print(amostra.to_string())
print(f"\n... {len(master)} linhas no total")

# Salvar amostra
amostra.to_csv("data/raw/master_sample.csv", index=False)

# =============================================================================
# RESUMO FINAL
# =============================================================================
print(f"\n{'='*70}")
print("PIPELINE CONCLUÍDO COM SUCESSO")
print(f"{'='*70}")
print(f"Master DataFrame: {master.shape}")
print(f"Arquivos gerados em data/raw/:")
for f in sorted(os.listdir("data/raw")):
    size_kb = os.path.getsize(f"data/raw/{f}") / 1024
    print(f"  {f:<45s} {size_kb:8.1f} KB")
print(f"{'='*70}")
