#!/usr/bin/env python3
"""
Modelagem Preditiva — TCC Previsao de Uso de Dinheiro em Especie.

Alvos:
  1. Estoque: cic_pct_gdp (papel-moeda / PIB, 305 obs mensais, 2001-2026)
  2. Fluxo:  pix_qtd_mi (Pix transacoes, 65 obs mensais, 2021-2026)

Modelos:
  - Random Forest Regressor
  - Gradient Boosting Regressor
  - Baseline: persistencia (naive)

Validacao:
  - TimeSeriesSplit (5 splits)
  - Metricas: MAE, RMSE, R2, MAPE

Output:
  - data/processed/resultados_modelagem.csv
  - data/figures/predicoes_estoque.png
  - data/figures/predicoes_fluxo.png
  - data/figures/feature_importance.png
"""

import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.impute import SimpleImputer

IN_ESTOQUE = "data/processed/features_mensal_estoque.parquet"
IN_FLUXO = "data/processed/features_mensal_fluxo.parquet"
OUT_RESULTS = "data/processed/resultados_modelagem.csv"
FIG_DIR = "data/figures"
os.makedirs(FIG_DIR, exist_ok=True)

N_SPLITS = 5
RANDOM_STATE = 42

# ── Funcoes ────────────────────────────────────────────────────

def mape(y_true, y_pred):
    """Mean Absolute Percentage Error, evita divisao por zero."""
    mask = np.abs(y_true) > 1e-8
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100

def baseline_persistence(y, n_lags=1):
    """Previsao ingenua: valor do periodo anterior."""
    pred = np.full(len(y), np.nan)
    pred[n_lags:] = y[:-n_lags]
    return pred

def evaluate_model(name, y_true, y_pred, target_name, n_train):
    """Calcula metricas."""
    return {
        "modelo": name,
        "target": target_name,
        "n_train": n_train,
        "n_test": len(y_true) - n_train,
        "mae": mean_absolute_error(y_true[n_train:], y_pred[n_train:]),
        "rmse": np.sqrt(mean_squared_error(y_true[n_train:], y_pred[n_train:])),
        "r2": r2_score(y_true[n_train:], y_pred[n_train:]),
        "mape": mape(y_true, y_pred),
    }

def run_backtest(X, y, dates, target_name, n_splits=N_SPLITS):
    """Executa backtesting com TimeSeriesSplit para RF e GBM."""
    tscv = TimeSeriesSplit(n_splits=n_splits)
    results = []
    all_preds = {}

    # Imputar NaN (poucos, devido a lags iniciais)
    imp = SimpleImputer(strategy="median")
    X_imp = pd.DataFrame(imp.fit_transform(X), columns=X.columns)

    models = {
        "RF": RandomForestRegressor(n_estimators=200, max_depth=10,
                                     min_samples_leaf=5, random_state=RANDOM_STATE,
                                     n_jobs=-1),
        "GBM": GradientBoostingRegressor(n_estimators=200, max_depth=5,
                                          min_samples_leaf=5, learning_rate=0.05,
                                          random_state=RANDOM_STATE),
    }

    for model_name, model in models.items():
        print(f"\n  {model_name}...")
        preds = np.full(len(y), np.nan)

        for fold, (train_idx, test_idx) in enumerate(tscv.split(X_imp)):
            X_tr, X_te = X_imp.iloc[train_idx], X_imp.iloc[test_idx]
            y_tr, y_te = y.iloc[train_idx], y.iloc[test_idx]

            model.fit(X_tr, y_tr)
            y_pred = model.predict(X_te)
            preds[test_idx] = y_pred

            fold_r2 = r2_score(y_te, y_pred)
            print(f"    Fold {fold+1}: treino={len(train_idx)}, teste={len(test_idx)}, R2={fold_r2:.4f}")

        # Baseline (persistencia)
        base = baseline_persistence(y.values)
        results.append(evaluate_model(model_name, y.values, preds,
                                       target_name, len(y) // 2))
        all_preds[model_name] = preds

        # Feature importance (apenas no ultimo fold para RF)
        if model_name == "RF" and hasattr(model, "feature_importances_"):
            imp_df = pd.DataFrame({
                "feature": X.columns,
                "importance": model.feature_importances_
            }).sort_values("importance", ascending=False).head(15)
            print(f"    Top 5 features: {list(imp_df['feature'].values[:5])}")

    # Baseline persistencia
    base_preds = baseline_persistence(y.values)
    results.append(evaluate_model("Persistencia", y.values, base_preds,
                                   target_name, len(y) // 2))
    all_preds["Persistencia"] = base_preds

    return results, all_preds, imp_df if model_name == "RF" else None

def plot_predictions(dates, y_true, preds_dict, target_name, filename):
    """Plota previsoes vs real."""
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(dates, y_true, label="Real", linewidth=1.5, color="black")

    colors = {"RF": "#2196F3", "GBM": "#4CAF50", "Persistencia": "#FF9800"}
    for name, pred in preds_dict.items():
        mask = ~np.isnan(pred)
        ax.plot(dates[mask], pred[mask], label=name, linewidth=1,
                color=colors.get(name, "gray"), alpha=0.8)

    ax.set_title(f"Previsoes — {target_name}", fontsize=14)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fp = os.path.join(FIG_DIR, filename)
    fig.savefig(fp, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  Grafico: {fp}")

# ── 1. Estoque (cic_pct_gdp) ────────────────────────────────────
print("=" * 60)
print("MODELO 1: ESTOQUE — CIC % PIB")
print("=" * 60)

df_e = pd.read_parquet(IN_ESTOQUE)
target_e = "target_estoque"
dates_e = pd.to_datetime(df_e["date"])
y_e = df_e[target_e]

exclude_e = ["date", target_e]
X_e = df_e.drop(columns=[c for c in exclude_e if c in df_e.columns])

print(f"X: {X_e.shape}, y: {y_e.shape}")
print(f"Periodo: {dates_e.iloc[0].date()} a {dates_e.iloc[-1].date()}")
print(f"Target stats: mean={y_e.mean():.2f}, std={y_e.std():.2f}, "
      f"min={y_e.min():.2f}, max={y_e.max():.2f}")

res_e, preds_e, fi_e = run_backtest(X_e, y_e, dates_e, "CIC % PIB (Estoque)")

# ── 2. Fluxo (pix_qtd_mi) ──────────────────────────────────────
print("\n" + "=" * 60)
print("MODELO 2: FLUXO — Pix Transacoes Mensais")
print("=" * 60)

df_f = pd.read_parquet(IN_FLUXO)
target_f = "target_fluxo"
dates_f = pd.to_datetime(df_f["date"])
y_f = df_f[target_f]

exclude_f = ["date", target_f]
X_f = df_f.drop(columns=[c for c in exclude_f if c in df_f.columns])

print(f"X: {X_f.shape}, y: {y_f.shape}")
print(f"Periodo: {dates_f.iloc[0].date()} a {dates_f.iloc[-1].date()}")
print(f"Target stats: mean={y_f.mean():.0f}, std={y_f.std():.0f}")

res_f, preds_f, fi_f = run_backtest(X_f, y_f, dates_f, "Pix Qtd (Fluxo)",
                                      n_splits=min(N_SPLITS, 3))

# ── 3. Consolidar resultados ────────────────────────────────────
print("\n" + "=" * 60)
print("RESULTADOS CONSOLIDADOS")
print("=" * 60)

all_results = pd.DataFrame(res_e + res_f)
all_results = all_results.round(4)
print(all_results.to_string(index=False))
all_results.to_csv(OUT_RESULTS, index=False)
print(f"\nResultados salvos: {OUT_RESULTS}")

# ── 4. Graficos ────────────────────────────────────────────────
print("\n=== Gerando graficos ===")
plot_predictions(dates_e, y_e.values, preds_e, "CIC % PIB", "predicoes_estoque.png")
plot_predictions(dates_f, y_f.values, preds_f, "Pix Transacoes (mi)", "predicoes_fluxo.png")

# Feature importance combinada
if fi_e is not None:
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    for ax, fi, title in [(axes[0], fi_e, "RF — Estoque (CIC % PIB)"),
                            (axes[1], fi_f if fi_f is not None else fi_e,
                             "RF — Fluxo (Pix)")]:
        if fi is not None:
            top = fi.head(12)
            ax.barh(range(len(top)), top["importance"].values)
            ax.set_yticks(range(len(top)))
            ax.set_yticklabels(top["feature"].values, fontsize=8)
            ax.set_title(title, fontsize=13)
            ax.invert_yaxis()

    plt.tight_layout()
    fi_path = os.path.join(FIG_DIR, "feature_importance.png")
    fig.savefig(fi_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  Feature importance: {fi_path}")

print("\n=== Modelagem concluida ===")
