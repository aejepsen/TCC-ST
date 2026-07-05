#!/usr/bin/env python3
"""
Coleta: FINDEX (World Bank) + Bancos Centrais Nacionais
TCC-ST: Previsao de Uso de Dinheiro em Especie
"""

import requests
import pandas as pd
import os
import time
from datetime import datetime

# =============================================================================
# PAISES
# =============================================================================
PAISES = {
    "BRA": "Brasil", "ARG": "Argentina", "CHL": "Chile", "COL": "Colombia",
    "PER": "Peru", "URY": "Uruguai", "ECU": "Equador", "PRY": "Paraguai",
    "BOL": "Bolivia", "VEN": "Venezuela", "GUY": "Guiana", "SUR": "Suriname",
    "PAN": "Panama", "CRI": "Costa Rica", "GTM": "Guatemala",
    "SLV": "El Salvador", "HND": "Honduras", "NIC": "Nicaragua",
    "DOM": "Rep. Dominicana",
    "PRT": "Portugal", "ESP": "Espanha", "DEU": "Alemanha", "AUS": "Australia",
}

# =============================================================================
# 1. FINDEX via World Bank API
# =============================================================================

# Indicadores FINDEX mais relevantes — formato CORRETO (dot notation)
# FINDEX editions: 2011 (Findex v1), 2014 (v2), 2017 (v3), 2021 (v4), 2024
# Naming: geralmente 'nome.t.d' onde t=total, d=denominator
FINDEX_INDICATORS = {
    # --- Acesso financeiro ---
    "account.t.d": "Account at financial institution (% age 15+)",
    # --- Meios de pagamento — cartoes ---
    "fin2.t.d": "Debit card ownership (% age 15+)",
    "fin10": "Credit card ownership (% age 15+)",
    # --- Pagamentos com cash ---
    "fin24": "Made in-store payment: cash only (% age 15+)",
    "fin27b": "Made cash payment on delivery, online (% age 15+)",
    "fin31d": "Made utility payment: cash only (% age 15+)",
    # --- Recebimento de salario/pagamentos cash ---
    "fin32.33.34c": "Public sector wages: cash only (% age 15+)",
    "fin34c": "Private sector wages: cash only (% age 15+)",
    "fin36c": "Payment for products: cash only (% age 15+)",
    # --- Derivados (subgroups) ---
    "fin31d.s": "Utility payment cash only (% who paid bills)",
    "fin27b.s": "Cash on delivery (% of online purchasers)",
    "fin32.33.34c.s": "Public sector wages cash (% who received)",
    "fin36c.s": "Product payment cash (% who sold products)",
}


def fetch_findex_country(iso3, indicator_id):
    """Busca um indicador FINDEX para um pais via World Bank API v2."""
    url = (
        f"https://api.worldbank.org/v2/country/{iso3}/indicator/"
        f"{indicator_id}?source=28&format=json&per_page=50"
    )
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            records = data[1] if len(data) > 1 and data[1] else []
            results = []
            for r in records:
                val = r.get("value")
                if val is not None:
                    results.append({
                        "country_iso3": iso3,
                        "indicator_id": indicator_id,
                        "year": int(r["date"]),
                        "value": float(val),
                    })
            return results
        else:
            print(f"  [{resp.status_code}] {iso3}/{indicator_id}")
            return []
    except Exception as e:
        print(f"  [ERR] {iso3}/{indicator_id}: {e}")
        return []


# =============================================================================
# 2. BANCOS CENTRAIS NACIONAIS
# =============================================================================

def fetch_bcb_brazil():
    """BCB - Dados Abertos: PIX transaction statistics (monthly, 2020-present)."""
    print("\n--- BCB Brasil: Estatisticas de Transacoes PIX ---")
    rows = []

    # BCB PIX API — correct OData endpoints from swagger
    base = ("https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/"
            "versao/v1/odata/EstatisticasTransacoesPix")

    # Collect monthly from 2020-11 to 2025-06
    for year in range(2020, 2026):
        for month in range(1, 13):
            if year == 2020 and month < 11:
                continue
            if year == 2025 and month > 6:
                break

            db_param = f"{year}{month:02d}"
            url = (
                f"{base}(Database=@Database)?$format=json"
                f"&@Database='{db_param}'"
            )
            try:
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    values = data.get("value", [])
                    if values:
                        # Sum total transactions across all participants
                        total_qty = sum(
                            v.get("Quantidade", 0)
                            for v in values
                            if v.get("Quantidade")
                        )
                        total_val = sum(
                            v.get("Valor", 0)
                            for v in values
                            if v.get("Valor")
                        )
                        if total_qty > 0:
                            rows.append({
                                "country_iso3": "BRA",
                                "year": year,
                                "month": month,
                                "pix_quantity": total_qty,
                                "pix_value_brl": total_val,
                                "source": "BCB PIX API",
                            })
                elif resp.status_code != 400:
                    print(f"  [{resp.status_code}] {db_param}")
            except Exception as e:
                print(f"  [ERR] {db_param}: {e}")
            time.sleep(0.1)

    if rows:
        # Aggregate to yearly
        df_pix = pd.DataFrame(rows)
        yearly = df_pix.groupby(["country_iso3", "year"]).agg(
            pix_qty_annual=("pix_quantity", "sum"),
            pix_value_brl_annual=("pix_value_brl", "sum"),
        ).reset_index()
        yearly.to_csv("data/raw/bcb_pix_brazil.csv", index=False)
        print(f"  OK: {len(df_pix)} meses, {len(yearly)} anos")
        print(f"  Saved: data/raw/bcb_pix_brazil.csv")
        return yearly
    else:
        print("  Sem dados")
        return pd.DataFrame()


def fetch_ecb_europe():
    """ECB Statistical Data Warehouse — PSS data for PT, ES, DE.
    Ambiente atual: DNS inacessivel (sdw-wsrest.ecb.europa.eu).
    Fallback: BIS CPMI via SDMX para ES e DE (ja coletado em fetch_bis_payments.py).
    Para PT: dados estao no agregado 'Euro area' do BIS CPMI.
    """
    print("\n--- ECB: Payment Statistics (PT, ES, DE) ---")
    print("  ECB SDW indisponivel (DNS resolution).")
    print("  Dados ES e DE disponiveis via BIS CPMI Red Book (WS_CPMI_CASHLESS).")
    print("  PT coberto apenas via agregado 'Euro area' do BIS.")
    print("  Alternativa: download manual em ecb.europa.eu/stats")
    return []


def fetch_rba_australia():
    """RBA — Reserve Bank of Australia Payments Data."""
    print("\n--- RBA Australia: Payments Data ---")
    # RBA provides Excel/CSV downloads, not a clean API
    # https://www.rba.gov.au/statistics/tables/xls/
    print("  RBA payments data: download manual from rba.gov.au/statistics/tables/")
    return []


def fetch_bcra_argentina():
    """BCRA — Banco Central Republica Argentina."""
    print("\n--- BCRA Argentina: Informe de Pagos Minoristas ---")
    print("  BCRA: informes mensuales en bcra.gob.ar")
    return []


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 70)
    print("FINDEX + BANCOS CENTRAIS — Meios de Pagamento")
    print(f"Inicio: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 70)

    os.makedirs("data/raw", exist_ok=True)

    # ------ PARTE 1: FINDEX ------
    print("\n" + "=" * 70)
    print("PARTE 1: World Bank FINDEX (survey 2011, 2014, 2017, 2021)")
    print("=" * 70)
    print(f"  Paises: {len(PAISES)} | Indicadores: {len(FINDEX_INDICATORS)}")
    print(f"  Total requisicoes: {len(PAISES) * len(FINDEX_INDICATORS)}")

    all_findex_rows = []
    total = len(PAISES) * len(FINDEX_INDICATORS)
    count = 0

    for iso3, nome in PAISES.items():
        for ind_id, ind_name in FINDEX_INDICATORS.items():
            count += 1
            results = fetch_findex_country(iso3, ind_id)
            all_findex_rows.extend(results)
            if count % 50 == 0:
                print(f"  Progresso: {count}/{total} "
                      f"({len(all_findex_rows)} dados coletados)")

        time.sleep(0.15)  # rate limiting

    print(f"\n  Total FINDEX dados: {len(all_findex_rows)}")

    if all_findex_rows:
        df_findex = pd.DataFrame(all_findex_rows)
        # Adicionar nomes
        df_findex["indicator_name"] = df_findex["indicator_id"].map(FINDEX_INDICATORS)

        # Pivot: linhas = pais-ano, colunas = indicador
        df_pivot = df_findex.pivot_table(
            index=["country_iso3", "year"],
            columns="indicator_name",
            values="value"
        ).reset_index()

        # Adicionar nome do pais
        df_pivot["country"] = df_pivot["country_iso3"].map(PAISES)

        # Salvar
        csv_path = "data/raw/findex_payments.csv"
        parquet_path = "data/raw/findex_payments.parquet"

        df_findex.to_csv(csv_path, index=False)
        df_findex.to_parquet(parquet_path, index=False, compression="snappy")
        print(f"  CSV: {csv_path} ({len(df_findex)} linhas)")
        print(f"  Parquet: {parquet_path}")

        # Pivot salvo separadamente
        df_pivot.to_csv("data/raw/findex_payments_wide.csv", index=False)
        print(f"  Wide: data/raw/findex_payments_wide.csv "
              f"({len(df_pivot)} linhas, {len(df_pivot.columns)} colunas)")

        # Cobertura
        print(f"\n  Cobertura:")
        print(f"  Paises com dados: {df_findex['country_iso3'].nunique()} / {len(PAISES)}")
        print(f"  Anos disponiveis: {sorted(df_findex['year'].unique())}")
        print(f"\n  Amostra (primeiras 10 linhas):")
        print(df_pivot.head(10).to_string())

    # ------ PARTE 2: BANCOS CENTRAIS ------
    print("\n" + "=" * 70)
    print("PARTE 2: Bancos Centrais Nacionais")
    print("=" * 70)

    fetch_bcb_brazil()
    fetch_ecb_europe()
    fetch_rba_australia()
    fetch_bcra_argentina()

    print("\n" + "=" * 70)
    print("NOTA: Bancos centrais latino-americanos nao tem APIs publicas")
    print("padronizadas. Dados precisam ser baixados manualmente:")
    print("  Chile:    bcentral.cl → Estadisticas → Sistemas de Pago")
    print("  Colombia: banrep.gov.co → Sistemas de Pago")
    print("  Peru:     bcrp.gob.pe → Estadisticas → Pagos")
    print("  Outros:   sites institucionais de cada BC")
    print("=" * 70)


if __name__ == "__main__":
    main()
