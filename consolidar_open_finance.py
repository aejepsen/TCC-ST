#!/usr/bin/env python3
"""Consolida CSVs de chamadas APIs Open Finance em um único DataFrame."""

import pandas as pd
import os, glob

SRC = "/home/aejepsen/Documentos/MBA-USP-ICMC/TCC-ST/open-finance"
DST = "/home/aejepsen/Documentos/projeto-portifolio/open-finance"

os.makedirs(DST, exist_ok=True)

# --- 1. Ler e concatenar ---
csvs = sorted(glob.glob(f"{SRC}/chamadas_apis_dados_cliente_*.csv"))
print(f"CSVs encontrados: {len(csvs)}")

dfs = []
for f in csvs:
    mes = os.path.basename(f).replace("chamadas_apis_dados_cliente_", "").replace(".csv", "")
    # Delimitador é vírgula, com BOM no início
    df_chunk = pd.read_csv(f, sep=",", encoding="utf-8-sig", low_memory=False)
    df_chunk["mes_referencia"] = mes
    print(f"\n  {mes}: {len(df_chunk):,} linhas, colunas={list(df_chunk.columns)[:5]}...")
    print(f"    report_date: {df_chunk['report_date'].iloc[0]} a {df_chunk['report_date'].iloc[-1]}")
    dfs.append(df_chunk)

df = pd.concat(dfs, ignore_index=True)

# --- 2. Tipos e limpeza ---
df["report_date"] = pd.to_datetime(df["report_date"], utc=True)
df["total_requests"] = pd.to_numeric(df["total_requests"], errors="coerce").fillna(0).astype(int)

# --- 3. Salvar ---
# Parquet (compacto, preserva tipos)
pq_path = os.path.join(DST, "open_finance_chamadas_apis.parquet")
df.to_parquet(pq_path, index=False)

# CSV amostra (100k linhas para visualizacao rapida)
sample = df.sample(n=min(100_000, len(df)), random_state=42)
csv_sample = os.path.join(DST, "open_finance_amostra_100k.csv")
sample.to_csv(csv_sample, index=False, sep=";")

# --- 4. Resumo ---
print(f"\nDataFrame consolidado: {len(df):,} linhas x {len(df.columns)} colunas")
print(f"Colunas: {list(df.columns)}")
print(f"Periodo: {df['report_date'].min().date()} a {df['report_date'].max().date()}")
print(f"Total de instituicoes client: {df['client_short_name'].nunique()}")
print(f"Total de instituicoes server: {df['server_short_name'].nunique()}")
print(f"Total de requisicoes: {df['total_requests'].sum():,}")
print(f"\nTop 10 familias de API por volume:")
top = df.groupby("family_name")["total_requests"].sum().sort_values(ascending=False).head(10)
for fam, val in top.items():
    print(f"  {fam}: {val:,.0f}")

print(f"\nTop 10 instituicoes cliente:")
top_cli = df.groupby("client_short_name")["total_requests"].sum().sort_values(ascending=False).head(10)
for inst, val in top_cli.items():
    print(f"  {inst}: {val:,.0f}")

print(f"\nArquivos salvos em: {DST}/")
print(f"  {os.path.basename(pq_path)} ({os.path.getsize(pq_path)/1024**2:.1f} MB)")
print(f"  {os.path.basename(csv_sample)} ({os.path.getsize(csv_sample)/1024**2:.1f} MB)")
