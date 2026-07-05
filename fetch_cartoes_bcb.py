#!/usr/bin/env python3
"""
Busca dados de cartoes de credito e debito e meios de pagamento do BCB:
  - SGS (series anuais): 25223, 25224, 25228, 25229
  - Dados Abertos (trimestrais via Olinda): MeiosdePagamentosTrimestralDA
  - Dados Abertos (mensais via Olinda): MeiosdePagamentosMensalDA

Salva em:
  - /home/aejepsen/Documentos/MBA-USP-ICMC/TCC-ST/
  - /home/aejepsen/Documentos/projeto-portfolio/open-finance/
"""

import pandas as pd
import requests
import time
import os

SGS_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json"
OLINDA_BASE = "https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata"

DIR_TCC = "/home/aejepsen/Documentos/MBA-USP-ICMC/TCC-ST"
DIR_OF = "/home/aejepsen/Documentos/projeto-portfolio/open-finance"
os.makedirs(DIR_TCC, exist_ok=True)
os.makedirs(DIR_OF, exist_ok=True)

# ── 1. SGS anual ───────────────────────────────────────────────
SGS_SERIES = {
    25223: "qtd_cartao_credito_milhoes",
    25224: "qtd_cartao_debito_milhoes",
    25229: "valor_cartao_credito_milhoes_reais",
    25228: "valor_cartao_debito_milhoes_reais",
}

print("=== SGS — Series anuais de cartoes ===")
dfs_sgs = {}
for cod, nome in SGS_SERIES.items():
    r = requests.get(SGS_URL.format(cod), timeout=30)
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.rename(columns={"valor": nome})
    dfs_sgs[cod] = df[["data", nome]].copy()
    print(f"  {cod} ({nome}): {len(df)} obs, {df['data'].min().date()} -> {df['data'].max().date()}")

sgs = dfs_sgs[25223]
for cod in [25224, 25229, 25228]:
    sgs = sgs.merge(dfs_sgs[cod], on="data", how="outer")
sgs["ano"] = sgs["data"].dt.year

sgs["ticket_medio_credito_reais"] = (
    sgs["valor_cartao_credito_milhoes_reais"]
    / sgs["qtd_cartao_credito_milhoes"]
)
sgs["ticket_medio_debito_reais"] = (
    sgs["valor_cartao_debito_milhoes_reais"]
    / sgs["qtd_cartao_debito_milhoes"]
)

print(f"SGS: {len(sgs)} linhas x {len(sgs.columns)} colunas")
print(sgs.tail(3).to_string())

# ── 2. Olinda — Trimestral ─────────────────────────────────────
# Funcao: MeiosdePagamentosTrimestralDA(trimestre='YYYYQ')
# Vai de 2018Q1 ate o trimestre mais recente

print("\n=== Olinda — Meios de Pagamentos Trimestrais ===")

def fetch_olinda_trimestre(trim):
    """Busca um trimestre no formato YYYYQ, ex: '20251'."""
    url = f"{OLINDA_BASE}/MeiosdePagamentosTrimestralDA(trimestre='{trim}')"
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    data = r.json()
    rows = data.get("value", [])
    return pd.DataFrame(rows)

# Tentar varios trimestres (2018Q1 ate 2026Q1)
trimestral_rows = []
for ano in range(2018, 2027):
    for q in range(1, 5):
        trim = f"{ano}{q}"
        try:
            df_t = fetch_olinda_trimestre(trim)
            if not df_t.empty:
                trimestral_rows.append(df_t)
                print(f"  {trim}: {len(df_t)} registros OK")
            else:
                print(f"  {trim}: vazio (fora do range)")
        except Exception as e:
            print(f"  {trim}: erro ({e})")
        time.sleep(0.5)  # respeitar rate limit

if trimestral_rows:
    df_trim = pd.concat(trimestral_rows, ignore_index=True)
    print(f"\nTrimestral consolidado: {len(df_trim)} linhas x {len(df_trim.columns)} colunas")
    print(f"Colunas: {list(df_trim.columns)}")
    print(df_trim.head(5).to_string())
else:
    df_trim = None
    print("Nenhum dado trimestral obtido.")

# ── 3. Olinda — Mensal ─────────────────────────────────────────
print("\n=== Olinda — Meios de Pagamentos Mensais ===")

def fetch_olinda_mensal(anomes):
    """Busca um mes no formato YYYYMM, ex: '202501'."""
    url = f"{OLINDA_BASE}/MeiosdePagamentosMensalDA(AnoMes='{anomes}')"
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    data = r.json()
    rows = data.get("value", [])
    return pd.DataFrame(rows)

# Tentar ultimos 24 meses
mensal_rows = []
for ano in range(2024, 2027):
    for mes in range(1, 13):
        anomes = f"{ano}{mes:02d}"
        try:
            df_m = fetch_olinda_mensal(anomes)
            if not df_m.empty:
                mensal_rows.append(df_m)
                print(f"  {anomes}: {len(df_m)} registros OK")
        except Exception as e:
            print(f"  {anomes}: erro ({e})")
        time.sleep(0.5)

if mensal_rows:
    df_mensal = pd.concat(mensal_rows, ignore_index=True)
    print(f"\nMensal consolidado: {len(df_mensal)} linhas x {len(df_mensal.columns)} colunas")
    print(f"Colunas: {list(df_mensal.columns)}")
    print(df_mensal.head(5).to_string())
else:
    df_mensal = None
    print("Nenhum dado mensal obtido.")

# ── 4. Salvar nos dois diretorios ──────────────────────────────
def save_df(df, base_name, dirs):
    for d in dirs:
        df.to_parquet(os.path.join(d, f"{base_name}.parquet"), index=False)
        df.to_csv(os.path.join(d, f"{base_name}.csv"), index=False, sep=";")
    print(f"  {base_name}.parquet + .csv salvos em {len(dirs)} diretorios")

dirs = [DIR_TCC, DIR_OF]

print("\n=== Salvando ===")
save_df(sgs, "cartoes_sgs_anual", dirs)

if df_trim is not None:
    save_df(df_trim, "meios_pagamentos_trimestral", dirs)

if df_mensal is not None:
    save_df(df_mensal, "meios_pagamentos_mensal", dirs)

print("\nConcluido.")
print(f"TCC: {DIR_TCC}/")
print(f"Portfolio: {DIR_OF}/")
ls_cmd = os.popen(f"ls -lah {DIR_OF}/cartoes_* {DIR_OF}/meios_* 2>/dev/null").read()
print(ls_cmd)
