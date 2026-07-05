#!/usr/bin/env python3
"""
Feature Engineering Mensal — TCC Previsao de Uso de Dinheiro em Especie.

Alvos:
  1. Estoque: br_cic_pct_gdp  (papel-moeda em circulacao / PIB)
  2. Fluxo:  br_pix_qtd_transacoes (proxy de demanda transacional)

Features:
  - Lags (1, 3, 6, 12 meses)
  - Medias moveis (3m, 6m, 12m)
  - Variacao YoY (%)
  - Regime dummy: pre-Pix (antes de nov/2020) / pos-Pix
  - IPCA mensal + acumulado 12m
  - Crescimento do PIB nominal 12m
  - Benchmark Australia: AU ATM saques
  - Interacao: digital (Pix qtde) x regime
  - Razao Pix / Papel-moeda (proxy de substituicao)

Output:
  - data/processed/features_mensal_estoque.parquet
  - data/processed/features_mensal_fluxo.parquet
  - data/figures/feature_correlations_mensal.png
  - data/figures/targets_mensal.png
"""

import pandas as pd
import numpy as np
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INPUT = "data/processed/pilot_br_au_monthly.csv"
OUT_DIR = "data/processed"
FIG_DIR = "data/figures"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

print("=== Carregando dados ===")
df = pd.read_csv(INPUT)
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date").reset_index(drop=True)

br = df[["date"]].copy()
br["cic_pct_gdp"] = df["br_cic_pct_gdp"]
br["pix_qtd_mi"] = df["br_pix_qtd_transacoes"] / 1e6
br["ipca_mensal"] = df["br_ipca_var_mensal_pct"]
br["pib_12m_brl_mi"] = df["br_pib_12m_brl_mi"]
br["papel_moeda_brl_mil"] = df["br_papel_moeda_circulacao_brl_mil"]
br["base_monetaria_brl_mil"] = df["br_base_monetaria_brl_mil"]
br["au_atm_saques_mil"] = df["au_atm_saques_mil"]
br["au_atm_saques_aud_mi"] = df["au_atm_saques_aud_mi"]

print(f"Periodo: {br['date'].min().date()} a {br['date'].max().date()}, {len(br)} linhas")

print("\n=== Feature Engineering ===")

for lag in [1, 3, 6, 12]:
    br[f"cic_lag_{lag}m"] = br["cic_pct_gdp"].shift(lag)
for w in [3, 6, 12]:
    br[f"cic_ma_{w}m"] = br["cic_pct_gdp"].rolling(w, min_periods=1).mean()
br["cic_var_1m"] = br["cic_pct_gdp"].pct_change() * 100
br["cic_var_3m"] = br["cic_pct_gdp"].pct_change(3) * 100
br["cic_var_12m"] = br["cic_pct_gdp"].pct_change(12) * 100

br["pm_var_1m"] = br["papel_moeda_brl_mil"].pct_change() * 100
br["pm_var_12m"] = br["papel_moeda_brl_mil"].pct_change(12) * 100
br["pm_ma_6m"] = br["papel_moeda_brl_mil"].rolling(6, min_periods=1).mean()

br["pib_cresc_12m"] = br["pib_12m_brl_mi"].pct_change(12) * 100
br["pib_cresc_1m"] = br["pib_12m_brl_mi"].pct_change() * 100

br["ipca_acum_12m"] = br["ipca_mensal"].rolling(12, min_periods=1).sum()
br["ipca_ma_3m"] = br["ipca_mensal"].rolling(3, min_periods=1).mean()

pix_start = pd.Timestamp("2020-11-01")
br["regime_pos_pix"] = (br["date"] >= pix_start).astype(int)
br["meses_desde_pix"] = ((br["date"] - pix_start).dt.days / 30.44).clip(lower=0)

br["pix_qtd_lag_1m"] = br["pix_qtd_mi"].shift(1)
br["pix_qtd_lag_3m"] = br["pix_qtd_mi"].shift(3)
br["pix_qtd_lag_6m"] = br["pix_qtd_mi"].shift(6)
br["pix_qtd_lag_12m"] = br["pix_qtd_mi"].shift(12)
br["pix_var_1m"] = br["pix_qtd_mi"].pct_change() * 100
br["pix_var_3m"] = br["pix_qtd_mi"].pct_change(3) * 100
br["pix_var_12m"] = br["pix_qtd_mi"].pct_change(12) * 100
br["pix_ma_3m"] = br["pix_qtd_mi"].rolling(3, min_periods=1).mean()
br["pix_ma_6m"] = br["pix_qtd_mi"].rolling(6, min_periods=1).mean()
br["pix_aceleracao"] = br["pix_var_3m"].diff()

br["razao_pix_pm"] = np.where(
    br["papel_moeda_brl_mil"] > 0,
    br["pix_qtd_mi"] / (br["papel_moeda_brl_mil"] / 1e6),
    np.nan)

br["mes"] = br["date"].dt.month
br["trimestre"] = br["date"].dt.quarter
br["ano"] = br["date"].dt.year
br["au_atm_var_12m"] = br["au_atm_saques_aud_mi"].pct_change(12) * 100

print(f"Total features geradas: {len(br.columns)}")

print("\n=== Preparando datasets finais ===")

target_estoque = "cic_pct_gdp"
feat_cols = [c for c in br.columns if c != "date"]

df_full = br.dropna(subset=[target_estoque]).copy()
y_estoque = df_full[target_estoque]
X_estoque = df_full[feat_cols].drop(columns=[target_estoque, "pix_qtd_mi"], errors="ignore")

min_valid = 12
X_e = X_estoque.iloc[min_valid:].reset_index(drop=True)
y_e = y_estoque.iloc[min_valid:].reset_index(drop=True)
d_e = df_full["date"].iloc[min_valid:].reset_index(drop=True)
print(f"Estoque: X={X_e.shape}, y={y_e.shape}, periodo={d_e.iloc[0].date()} a {d_e.iloc[-1].date()}")

target_fluxo = "pix_qtd_mi"
df_f = br.dropna(subset=[target_fluxo]).copy()
y_f = df_f[target_fluxo]
X_f = df_f[feat_cols].drop(columns=[target_fluxo, "cic_pct_gdp"], errors="ignore")

min_f = 3
X_f = X_f.iloc[min_f:].reset_index(drop=True)
y_f = y_f.iloc[min_f:].reset_index(drop=True)
d_f = df_f["date"].iloc[min_f:].reset_index(drop=True)
print(f"Fluxo:   X={X_f.shape}, y={y_f.shape}, periodo={d_f.iloc[0].date()} a {d_f.iloc[-1].date()}")

# Salvar
for X, y, d, name in [(X_e, y_e, d_e, "estoque"), (X_f, y_f, d_f, "fluxo")]:
    out = pd.DataFrame(X)
    out["date"] = d.values
    out[f"target_{name}"] = y.values
    path = os.path.join(OUT_DIR, f"features_mensal_{name}.parquet")
    out.to_parquet(path, index=False)
    print(f"  Salvo: {path}")

# Correlograma
print("\n=== Gerando correlacoes ===")
fig, axes = plt.subplots(1, 2, figsize=(18, 8))

for ax, X, y, title in [
    (axes[0], X_e, y_e, "Features vs CIC % PIB (Estoque)"),
    (axes[1], X_f, y_f, "Features vs Pix Qtd (Fluxo)")
]:
    nums = X.select_dtypes(include=[np.number])
    corr = nums.corrwith(y).sort_values(ascending=False).dropna().head(15)
    ax.barh(range(len(corr)), corr.values)
    ax.set_yticks(range(len(corr)))
    ax.set_yticklabels(corr.index, fontsize=7)
    ax.set_title(title, fontsize=12)
    ax.axvline(0, color="gray", linestyle="--")
    ax.invert_yaxis()

plt.tight_layout()
cp = os.path.join(FIG_DIR, "feature_correlations_mensal.png")
fig.savefig(cp, dpi=120, bbox_inches="tight")
plt.close()
print(f"Correlograma: {cp}")

# Serie temporal dos targets
fig, axes = plt.subplots(2, 1, figsize=(14, 8))
axes[0].plot(d_e, y_e, linewidth=1, color="navy")
axes[0].axvline(pix_start, color="red", linestyle="--", alpha=0.5, label="Inicio Pix")
axes[0].set_title("Target Estoque: CIC % PIB", fontsize=13)
axes[0].set_ylabel("% PIB")
axes[0].legend(fontsize=9)
axes[0].grid(alpha=0.3)

axes[1].plot(d_f, y_f, linewidth=1, color="darkgreen")
axes[1].set_title("Target Fluxo: Pix — Transacoes Mensais (milhoes)", fontsize=13)
axes[1].set_ylabel("Milhoes transacoes")
axes[1].grid(alpha=0.3)

plt.tight_layout()
tp = os.path.join(FIG_DIR, "targets_mensal.png")
fig.savefig(tp, dpi=120, bbox_inches="tight")
plt.close()
print(f"Serie targets: {tp}")

print("\n=== Feature Engineering Mensal concluido ===")
