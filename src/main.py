"""
main.py — Orquestrador da coleta de dados do projeto TCC-ST.

Pipeline de execução:
  1. World Bank API → indicadores macro, tecnológicos e financeiros
  2. BIS CPMI API   → moeda em circulação (target variable)
  3. ILOStat API    → informalidade da economia (feature contextual)
  4. Merge → Master DataFrame unificado
  5. Export → CSV e Parquet em data/raw/

Uso:
  python src/main.py
"""

import os
import sys
from datetime import datetime

import pandas as pd

# Garantir que o pacote src/ está no path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import (
    ALL_COUNTRIES,
    ANO_FIM,
    ANO_INICIO,
    INDICADORES,
)
from src.fetch_worldbank import fetch_worldbank_wbgapi
from src.fetch_bis import (
    BIS_UNCOVERED,
    fetch_bis_currency_circulation,
    get_bis_uncovered_summary,
)
from src.fetch_ilo import fetch_ilo_informality, get_ilo_coverage_summary


def ensure_dirs() -> str:
    """Cria estrutura de diretórios e retorna o path base."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for sub in ["data/raw", "data/processed", "notebooks", "models"]:
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    return base


def merge_all_sources(
    df_wb: pd.DataFrame,
    df_bis: pd.DataFrame,
    df_ilo: pd.DataFrame,
) -> pd.DataFrame:
    """
    Unifica as três fontes em um Master DataFrame.

    Estratégia de merge:
      - Chave composta: (iso3, year)
      - Left join a partir do World Bank (fonte mais abrangente)
      - Preenche currency_in_circulation com FM.LBL.BMNY.CN (broad money)
        para países não cobertos pelo BIS
      - Preenche informality_pct com 3.0 para países desenvolvidos sem dado ILO
    """
    print("\n" + "=" * 60)
    print("MERGE: Consolidando fontes no Master DataFrame")
    print("=" * 60)

    # Base: World Bank
    master = df_wb.copy()
    print(f"  Base (World Bank): {master.shape}")

    # Merge BIS
    if not df_bis.empty:
        df_bis_merge = df_bis[["iso3", "year", "currency_in_circulation"]].copy()
        master = master.merge(df_bis_merge, on=["iso3", "year"], how="left")
        cobertura_bis = master["currency_in_circulation"].notna().sum()
        print(f"  + BIS (currency_in_circulation): {cobertura_bis} obs preenchidas "
              f"de {len(master)}")
    else:
        master["currency_in_circulation"] = None
        print("  + BIS: sem dados (coluna criada com NaN)")

    # Preencher países não cobertos pelo BIS com broad_money como proxy
    # (broad_money_pct_gdp * gdp_usd / 100) ≈ valor absoluto aproximado
    # Nota: isso é uma estimativa grosseira — o ideal é buscar dados
    # de bancos centrais locais.
    mask_uncovered = master["iso3"].isin(BIS_UNCOVERED) & master["currency_in_circulation"].isna()
    if mask_uncovered.any():
        # broad_money_pct_gdp é % do PIB; multiplicar pelo PIB dá valor absoluto
        # Mas broad money inclui depósitos, então é superestimado. Ajuste: ~15-30%
        # do broad money é moeda física em economias em desenvolvimento.
        # Aqui usamos 20% como estimativa inicial (será calibrado).
        master.loc[mask_uncovered, "currency_in_circulation_proxy"] = (
            master.loc[mask_uncovered, "broad_money_pct_gdp"]
            * master.loc[mask_uncovered, "gdp_usd"]
            / 100.0
            * 0.20
        )
        n = mask_uncovered.sum()
        print(f"  ~ Proxy para {n} obs de países não-BIS (20% do broad money)")

    # Merge ILO
    if not df_ilo.empty:
        df_ilo_merge = df_ilo[["iso3", "year", "informality_pct"]].copy()
        master = master.merge(df_ilo_merge, on=["iso3", "year"], how="left")
        cobertura_ilo = master["informality_pct"].notna().sum()
        print(f"  + ILO (informality_pct): {cobertura_ilo} obs preenchidas "
              f"de {len(master)}")
    else:
        master["informality_pct"] = None
        print("  + ILO: sem dados (coluna criada com NaN)")

    # Preencher países desenvolvidos (Europa & Oceania) com ~3%
    mask_dev = (
        master["bloco"] == "Europa & Oceania"
    ) & master["informality_pct"].isna()
    if mask_dev.any():
        master.loc[mask_dev, "informality_pct"] = 3.0
        print(f"  ~ Imputado 3.0% para {mask_dev.sum()} obs de países desenvolvidos")

    # Reordenar colunas
    col_order = [
        "iso3", "country", "bloco", "year",
        "gdp_usd", "gdp_per_capita_usd", "fdi_pct_gdp", "population",
        "internet_users_pct", "mobile_subs_per_100",
        "broad_money_pct_gdp",
        "currency_in_circulation", "currency_in_circulation_proxy",
        "informality_pct",
    ]
    col_order = [c for c in col_order if c in master.columns]
    master = master[col_order]

    print(f"\n  ✓ Master DataFrame: {master.shape[0]} linhas × {master.shape[1]} colunas")
    print(f"  ✓ Países: {master['iso3'].nunique()}")
    print(f"  ✓ Período: {master['year'].min()}–{master['year'].max()}")

    return master


def export_data(master: pd.DataFrame, base_dir: str) -> None:
    """Exporta o Master DataFrame em CSV e Parquet."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_dir = os.path.join(base_dir, "data", "raw")

    csv_path = os.path.join(raw_dir, f"master_cash_usage_{timestamp}.csv")
    parquet_path = os.path.join(raw_dir, f"master_cash_usage_{timestamp}.parquet")

    master.to_csv(csv_path, index=False, encoding="utf-8")
    print(f"\n  ✓ CSV exportado: {csv_path}")

    master.to_parquet(parquet_path, index=False, compression="snappy")
    print(f"  ✓ Parquet exportado: {parquet_path}")

    # Última versão (symlink lógico — sobrescreve)
    latest_csv = os.path.join(raw_dir, "master_cash_usage_latest.csv")
    master.to_csv(latest_csv, index=False, encoding="utf-8")
    print(f"  ✓ Atualizado: {latest_csv}")


def generate_report(master: pd.DataFrame, base_dir: str) -> None:
    """Gera relatório de qualidade dos dados."""
    print("\n" + "=" * 60)
    print("RELATÓRIO DE QUALIDADE")
    print("=" * 60)

    total = len(master)
    print(f"\n  Total de observações: {total}")

    print("\n  Completude por coluna (%):")
    for col in master.columns:
        if col in ("iso3", "country", "bloco", "year"):
            continue
        pct = master[col].notna().mean() * 100
        bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
        print(f"    {col:<35s} {bar} {pct:5.1f}%")

    print("\n  Observações por bloco:")
    print(master.groupby("bloco").size().to_string())

    print("\n  Países por bloco:")
    for bloco in master["bloco"].unique():
        paises = master[master["bloco"] == bloco]["country"].unique()
        print(f"    {bloco}: {', '.join(sorted(paises))}")


def main():
    """Pipeline completo de coleta e consolidação."""
    print("=" * 60)
    print("TCC-ST: CASH USAGE PREDICTION — DATA COLLECTION PIPELINE")
    print(f"Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    base_dir = ensure_dirs()

    # ── Etapa 1: World Bank ─────────────────────────────────────────
    print("\n[1/3] World Bank API — Indicadores macro, tecnológicos e financeiros")
    df_wb = fetch_worldbank_wbgapi()

    # ── Etapa 2: BIS ─────────────────────────────────────────────────
    print("\n[2/3] BIS CPMI API — Moeda em Circulação (variável target)")
    df_bis = fetch_bis_currency_circulation()
    uncovered = get_bis_uncovered_summary()
    if not uncovered.empty:
        print("\n  Países sem cobertura BIS (usarão proxy):")
        for _, row in uncovered.iterrows():
            print(f"    - {row['country']} ({row['iso3']}) → {row['proxy_recomendado']}")

    # ── Etapa 3: ILO ─────────────────────────────────────────────────
    print("\n[3/3] ILOStat API — Informalidade da economia")
    df_ilo = fetch_ilo_informality()

    # ── Merge ───────────────────────────────────────────────────────
    master = merge_all_sources(df_wb, df_bis, df_ilo)

    # ── Export ──────────────────────────────────────────────────────
    export_data(master, base_dir)

    # ── Relatório ───────────────────────────────────────────────────
    generate_report(master, base_dir)

    print("\n" + "=" * 60)
    print("PIPELINE CONCLUÍDO")
    print(f"Término: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Master DataFrame: {master.shape}")
    print("=" * 60)

    return master


if __name__ == "__main__":
    df = main()
