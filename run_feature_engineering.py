#!/usr/bin/env python3
"""
Feature Engineering + Exploratory Data Analysis (EDA)
TCC-ST: Cash Usage Prediction
"""
import os, warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans

warnings.filterwarnings('ignore')
sns.set_style("whitegrid")
plt.rcParams.update({'font.size': 11, 'figure.dpi': 120})

# Mapeamento de códigos ISO3 para nomes (para anotações em gráficos)
COUNTRY_NAMES = {
    "ARG": "Argentina", "AUS": "Austrália", "BOL": "Bolívia",
    "BRA": "Brasil", "CHL": "Chile", "COL": "Colômbia",
    "CRI": "Costa Rica", "DEU": "Alemanha", "DOM": "Rep. Dominicana",
    "ECU": "Equador", "ESP": "Espanha", "GTM": "Guatemala",
    "GUY": "Guiana", "HND": "Honduras", "NIC": "Nicarágua",
    "PAN": "Panamá", "PER": "Peru", "PRT": "Portugal",
    "PRY": "Paraguai", "SLV": "El Salvador", "SUR": "Suriname",
    "URY": "Uruguai", "VEN": "Venezuela",
}

TARGET = "broad_money_pct_gdp"

# =============================================================================
# 1. CARREGAR DADOS
# =============================================================================
print("=" * 70)
print("1. CARREGANDO MASTER DATAFRAME")
print("=" * 70)

df = pd.read_csv("data/raw/master_cash_usage_latest.csv")
print(f"Shape original: {df.shape}")
print(f"Países: {df['iso3'].nunique()} | Período: {df['year'].min()}–{df['year'].max()}")

# Ordenar para operações de série temporal
df = df.sort_values(["iso3", "year"]).reset_index(drop=True)

# =============================================================================
# 2. FEATURE ENGINEERING
# =============================================================================
print("\n" + "=" * 70)
print("2. FEATURE ENGINEERING")
print("=" * 70)

# 2.1 Índice de digitalização (composite score 0-1)
print("\n2.1 Índice de Digitalização")
df["digital_index"] = (
    df["internet_users_pct"].fillna(df.groupby("iso3")["internet_users_pct"].transform("median")) / 100.0 * 0.5 +
    df["mobile_subs_per_100"].fillna(df.groupby("iso3")["mobile_subs_per_100"].transform("median")) / 200.0 * 0.5
)
print(f"   range [{df['digital_index'].min():.3f}, {df['digital_index'].max():.3f}]")

# 2.2 Razão consumo/poupança
print("\n2.2 Razão Consumo/Poupança")
df["consumption_savings_ratio"] = (
    df["final_consumption_pct_gdp"] / df["gross_savings_pct_gdp"].replace(0, np.nan)
)
print(f"   {df['consumption_savings_ratio'].notna().sum()} valores")

# 2.3 Lags temporais
print("\n2.3 Lags (t-1, t-2)")
lag_features = [
    "gdp_per_capita_usd", "fdi_pct_gdp", "internet_users_pct",
    "mobile_subs_per_100", "vulnerable_employment_pct",
    "atms_per_100k_adults", "digital_index", TARGET
]
if "inflation_pct" in df.columns:
    lag_features.append("inflation_pct")

for col in lag_features:
    for lag in [1, 2]:
        df[f"{col}_lag{lag}"] = df.groupby("iso3")[col].shift(lag)
print(f"   Criados para {len(lag_features)} features × 2 lags")

# 2.4 Médias móveis
print("\n2.4 Médias móveis (3 e 5 anos)")
rolling_features = [
    "gdp_per_capita_usd", "fdi_pct_gdp", "vulnerable_employment_pct",
    "atms_per_100k_adults", TARGET
]

for col in rolling_features:
    for window in [3, 5]:
        df[f"{col}_ma{window}"] = df.groupby("iso3")[col].transform(
            lambda x: x.rolling(window, min_periods=1).mean()
        )
print(f"   Criadas para {len(rolling_features)} features × 2 janelas")

# 2.5 Taxa de variação anual (YoY %)
print("\n2.5 Variação ano-a-ano (YoY %)")
yoy_features = ["gdp_per_capita_usd", "internet_users_pct", "mobile_subs_per_100", TARGET]

for col in yoy_features:
    df[f"{col}_yoy"] = df.groupby("iso3")[col].pct_change() * 100
    df[f"{col}_yoy"] = df[f"{col}_yoy"].clip(-100, 100)
print(f"   Criadas para {len(yoy_features)} features")

# 2.6 Aceleração digital (2ª derivada)
print("\n2.6 Aceleração digital")
df["digital_acceleration"] = df.groupby("iso3")["digital_index"].diff().diff()
print(f"   {df['digital_acceleration'].notna().sum()} valores")

# 2.7 Interação informalidade × digital
print("\n2.7 Interação: informalidade × digital")
df["informal_digital_interact"] = (
    df["vulnerable_employment_pct"] / 100.0 * (1.0 - df["digital_index"])
)
print(f"   {df['informal_digital_interact'].notna().sum()} valores")

# 2.8 PIB growth %
print("\n2.8 Taxa de crescimento do PIB per capita")
df["gdp_growth_pct"] = df.groupby("iso3")["gdp_per_capita_usd"].pct_change() * 100
df["gdp_growth_pct"] = df["gdp_growth_pct"].clip(-50, 50)

feature_cols = [c for c in df.columns if c not in ["iso3", "country", "bloco", "year"]]
print(f"\nTotal de features: {len(feature_cols)}")

# =============================================================================
# 3. EDA — EXPLORATORY DATA ANALYSIS
# =============================================================================
print("\n" + "=" * 70)
print("3. ANÁLISE EXPLORATÓRIA (EDA)")
print("=" * 70)

os.makedirs("data/processed", exist_ok=True)
os.makedirs("data/figures", exist_ok=True)

# 3.1 Tendências do target por bloco
print("\n3.1 Tendências do target por bloco")
BLOCOS_PRESENTES = [b for b in ["America do Sul", "America Central", "Europa & Oceania"]
                    if b in df["bloco"].unique()]
fig, axes = plt.subplots(1, max(len(BLOCOS_PRESENTES), 1),
                         figsize=(6 * max(len(BLOCOS_PRESENTES), 1), 5), squeeze=False)
axes = axes[0]
for ax, bloco in zip(axes, BLOCOS_PRESENTES):
    bloco_df = df[df["bloco"] == bloco]
    for iso3 in bloco_df["iso3"].unique():
        pais_df = bloco_df[bloco_df["iso3"] == iso3].dropna(subset=[TARGET])
        if len(pais_df) >= 5:
            ax.plot(pais_df["year"], pais_df[TARGET], '-o', markersize=2,
                    label=COUNTRY_NAMES.get(iso3, iso3), alpha=0.7, linewidth=1)
    ax.set_title(f"{bloco}\nBroad Money (% PIB)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Ano"); ax.set_ylabel("% do PIB")
    ax.legend(fontsize=7, loc='best')
    ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("data/figures/target_trends_by_block.png", dpi=150, bbox_inches="tight")
plt.close()
print("   ✓ data/figures/target_trends_by_block.png")

# 3.2 Tendências da digitalização
print("\n3.2 Tendências digitais por bloco")
fig, axes = plt.subplots(1, max(len(BLOCOS_PRESENTES), 1),
                         figsize=(6 * max(len(BLOCOS_PRESENTES), 1), 5), squeeze=False)
axes = axes[0]
for ax, bloco in zip(axes, BLOCOS_PRESENTES):
    bloco_df = df[df["bloco"] == bloco]
    for iso3 in bloco_df["iso3"].unique():
        pais_df = bloco_df.dropna(subset=["digital_index"])
        pais_df = pais_df[pais_df["iso3"] == iso3]
        if len(pais_df) >= 5:
            ax.plot(pais_df["year"], pais_df["digital_index"], '-o', markersize=2,
                    label=COUNTRY_NAMES.get(iso3, iso3), alpha=0.7, linewidth=1)
    ax.set_title(f"{bloco}\nÍndice de Digitalização (0-1)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Ano"); ax.set_ylabel("Digital Index")
    ax.set_ylim(0, 1)
    ax.legend(fontsize=7, loc='lower right')
    ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("data/figures/digital_trends_by_block.png", dpi=150, bbox_inches="tight")
plt.close()
print("   ✓ data/figures/digital_trends_by_block.png")

# 3.3 Matriz de correlação
print("\n3.3 Matriz de correlação")
core_features = [
    TARGET, "gdp_per_capita_usd", "fdi_pct_gdp",
    "internet_users_pct", "mobile_subs_per_100",
    "vulnerable_employment_pct", "atms_per_100k_adults",
    "gross_savings_pct_gdp", "final_consumption_pct_gdp",
    "digital_index", "consumption_savings_ratio"
]
if "inflation_pct" in df.columns:
    core_features.append("inflation_pct")
corr_df = df[core_features].corr()

fig, ax = plt.subplots(figsize=(13, 10))
mask = np.triu(np.ones_like(corr_df, dtype=bool), k=1)
sns.heatmap(corr_df, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r",
            center=0, vmin=-1, vmax=1, square=True,
            linewidths=0.5, cbar_kws={"shrink": 0.8},
            annot_kws={"size": 8}, ax=ax)
ax.set_title("Matriz de Correlação — Features Principais", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.savefig("data/figures/correlation_matrix.png", dpi=150, bbox_inches="tight")
plt.close()
print("   ✓ data/figures/correlation_matrix.png")

# Correlação com o target
print("\n   Correlações com broad_money_pct_gdp (target):")
target_corr = corr_df[TARGET].drop(TARGET).sort_values(ascending=False)
for feat, val in target_corr.items():
    bar = "█" * max(0, int(abs(val) * 20))
    direction = "+" if val > 0 else "-"
    print(f"   {direction} {feat:<35s} {val:+6.3f} {bar}")

# 3.4 Detecção de Curva em S (digital transition)
print("\n3.4 Curva em S: Digitalização × Target")
recent_years = df["year"] >= df["year"].max() - 5
digital_recent = df[recent_years].groupby("iso3").agg(
    country=("country", "first"),
    bloco=("bloco", "first"),
    digital_2023=("digital_index", "last"),
    internet_2023=("internet_users_pct", "last"),
    cash_2023=(TARGET, "last"),
    cash_change_5y=(TARGET, lambda x: x.pct_change().mean() * 100 if len(x.dropna()) >= 4 else np.nan),
    digital_accel=("digital_acceleration", "mean"),
    vulnerable_emp=("vulnerable_employment_pct", "last"),
    atms=("atms_per_100k_adults", "last"),
    gdp_pc=("gdp_per_capita_usd", "last"),
).reset_index()

# Classificação baseada em thresholds
digital_recent["digital_stage"] = "Transição Acelerada"
digital_recent.loc[digital_recent["digital_2023"] > 0.75, "digital_stage"] = "Cash-Stable"
digital_recent.loc[digital_recent["digital_2023"] < 0.35, "digital_stage"] = "Cash-Dependent"

print("\n   Classificação por estágio digital:")
for _, row in digital_recent.sort_values("digital_2023", ascending=False).iterrows():
    print(f"   {row['country']:<20s} {row['bloco']:<20s} {row['digital_stage']:<20s} "
          f"digital={row['digital_2023']:.3f}  cash={row['cash_2023']:.1f}")

# Gráfico de dispersão
fig, ax = plt.subplots(figsize=(10, 7))
colors_map = {"Cash-Stable": "#2ecc71", "Transição Acelerada": "#f39c12", "Cash-Dependent": "#e74c3c"}
for stage, color in colors_map.items():
    subset = digital_recent[digital_recent["digital_stage"] == stage]
    ax.scatter(subset["digital_2023"], subset["cash_2023"],
               c=color, label=stage, s=120, edgecolors='white', linewidth=1.5, zorder=3)
    for _, row in subset.iterrows():
        ax.annotate(COUNTRY_NAMES.get(row["iso3"], row["iso3"]), (row["digital_2023"], row["cash_2023"]),
                    fontsize=7, ha='center', va='bottom',
                    xytext=(0, 6), textcoords='offset points')
ax.set_xlabel("Índice de Digitalização (2023)", fontsize=12)
ax.set_ylabel("Broad Money (% PIB, 2023)", fontsize=12)
ax.set_title("Curva em S: Digitalização × Liquidez Monetária", fontsize=14, fontweight="bold")
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("data/figures/s_curve_digital_vs_cash.png", dpi=150, bbox_inches="tight")
plt.close()
print("   ✓ data/figures/s_curve_digital_vs_cash.png")

# 3.5 Pairplot
print("\n3.5 Matriz de dispersão (pairplot)")
pair_features = [
    TARGET, "digital_index", "gdp_per_capita_usd",
    "vulnerable_employment_pct", "atms_per_100k_adults"
]
pair_df = df.dropna(subset=pair_features)[pair_features].rename(columns={
    TARGET: "Broad Money (%PIB)",
    "digital_index": "Digital Index",
    "gdp_per_capita_usd": "GDP per capita (US$)",
    "vulnerable_employment_pct": "Vulnerable Emp. (%)",
    "atms_per_100k_adults": "ATMs /100k adults"
})

g = sns.pairplot(pair_df, diag_kind="kde", plot_kws={"alpha": 0.4, "s": 15}, corner=True)
g.fig.suptitle("Matriz de Dispersão — Features Principais", y=1.01, fontsize=14, fontweight="bold")
g.fig.set_size_inches(10, 10)
plt.tight_layout()
plt.savefig("data/figures/pairplot_features.png", dpi=150, bbox_inches="tight")
plt.close()
print("   ✓ data/figures/pairplot_features.png")

# 3.6 PCA + K-Means (países no ano mais recente)
# Requer múltiplos países — pulado no modo piloto (1 país)
print("\n3.6 PCA + K-Means (dados 2023)")
pca_features = [
    "gdp_per_capita_usd", "fdi_pct_gdp", "internet_users_pct",
    "mobile_subs_per_100", "vulnerable_employment_pct",
    "atms_per_100k_adults", "digital_index", TARGET
]
pca_df = df[df["year"] == 2023].dropna(subset=pca_features).copy()
pca_df = pca_df.set_index("iso3")

RODAR_CLUSTERING = len(pca_df) >= 6
if not RODAR_CLUSTERING:
    print(f"   ⚠ Apenas {len(pca_df)} país(es) com dados completos em 2023 — "
          "PCA/K-Means requer amostra multi-país; etapa pulada (modo piloto).")

if RODAR_CLUSTERING:
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(pca_df[pca_features])

    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_scaled)
    pca_df["PC1"] = X_pca[:, 0]
    pca_df["PC2"] = X_pca[:, 1]

    var_exp = pca.explained_variance_ratio_
    print(f"   Variância explicada: PC1={var_exp[0]:.1%}, PC2={var_exp[1]:.1%}")

    # K-Means
    kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
    pca_df["cluster_kmeans"] = kmeans.fit_predict(X_scaled)

    # Nomear clusters baseado no digital_index médio
    cluster_names = {}
    for c in range(3):
        mean_digital = pca_df[pca_df["cluster_kmeans"] == c]["digital_index"].mean()
        if mean_digital < 0.4:
            cluster_names[c] = "Cash-Dependent"
        elif mean_digital > 0.7:
            cluster_names[c] = "Cash-Stable"
        else:
            cluster_names[c] = "Transição Acelerada"

    pca_df["cluster_label"] = pca_df["cluster_kmeans"].map(cluster_names)

    fig, ax = plt.subplots(figsize=(10, 8))
    colors_c = {"Cash-Stable": "#2ecc71", "Transição Acelerada": "#f39c12", "Cash-Dependent": "#e74c3c"}
    for label, color in colors_c.items():
        subset = pca_df[pca_df["cluster_label"] == label]
        ax.scatter(subset["PC1"], subset["PC2"], c=color, label=label,
                   s=120, edgecolors='white', linewidth=1.5)
        for iso3, row in subset.iterrows():
            ax.annotate(COUNTRY_NAMES.get(iso3, iso3), (row["PC1"], row["PC2"]),
                        fontsize=7, ha='center', va='bottom',
                        xytext=(0, 6), textcoords='offset points')
    ax.set_xlabel(f"PC1 ({var_exp[0]:.1%} var.)", fontsize=12)
    ax.set_ylabel(f"PC2 ({var_exp[1]:.1%} var.)", fontsize=12)
    ax.set_title("PCA + K-Means: Agrupamento de Países (2023)", fontsize=14, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("data/figures/pca_clusters.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("   ✓ data/figures/pca_clusters.png")

    print("\n   Agrupamento K-Means:")
    for label in ["Cash-Dependent", "Transição Acelerada", "Cash-Stable"]:
        paises = pca_df[pca_df["cluster_label"] == label].index.tolist()
        nomes = sorted([COUNTRY_NAMES.get(p, p) for p in paises])
        print(f"   {label} ({len(paises)}): {', '.join(nomes)}")

# =============================================================================
# 4. EXPORTAR DATASET
# =============================================================================
print("\n" + "=" * 70)
print("4. EXPORTAÇÃO")
print("=" * 70)

if RODAR_CLUSTERING:
    cluster_map = pca_df[["cluster_label"]].reset_index()
    cluster_map.columns = ["iso3", "cluster_label"]
    df = df.merge(cluster_map, on="iso3", how="left")
else:
    df["cluster_label"] = np.nan

out_cols = [c for c in df.columns if c not in ["country", "bloco"]]
df_out = df[out_cols]

df_out.to_csv("data/processed/features_engineered.csv", index=False)
df_out.to_parquet("data/processed/features_engineered.parquet", index=False, compression="snappy")

print(f"✓ data/processed/features_engineered.csv")
print(f"✓ data/processed/features_engineered.parquet")
print(f"Shape: {df_out.shape} | Features: {len(df_out.columns)}")

# =============================================================================
# 5. RESUMO FINAL
# =============================================================================
print("\n" + "=" * 70)
print("RESUMO: FEATURE ENGINEERING + EDA")
print("=" * 70)
print(f"""
Features: {len(df_out.columns)} colunas
Inclui: lags (t-1, t-2), médias móveis (3, 5 anos), YoY %,
        digital_index, aceleração digital, interações, cluster label

Clusters identificados:
  Cash-Dependent:     economias com baixa digitalização, alta informalidade
  Transição Acelerada: em processo de transformação digital
  Cash-Stable:        alta digitalização, baixo uso de cash

Arquivos:
  data/processed/features_engineered.csv
  data/processed/features_engineered.parquet
  data/figures/target_trends_by_block.png
  data/figures/digital_trends_by_block.png
  data/figures/correlation_matrix.png
  data/figures/s_curve_digital_vs_cash.png
  data/figures/pairplot_features.png
  data/figures/pca_clusters.png
""")
print("=" * 70)
