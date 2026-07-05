#!/usr/bin/env python3
"""
Coleta de dados de bancos centrais — piloto Brasil × benchmark Austrália
TCC-ST: Previsão de Uso de Dinheiro em Espécie

Fontes:
  BCB — API SGS (api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados)
    1788  Papel-moeda em circulação (saldo fim de período, R$ mil, mensal)
    1786  Base monetária restrita (saldo fim de período, R$ mil, mensal)
    4382  PIB acumulado 12 meses, valores correntes (R$ milhões, mensal)
    433   IPCA — variação mensal (%)

  BCB — API SPI/Olinda (olinda.bcb.gov.br/olinda/servico/SPI/versao/v1/odata)
    PixLiquidadosAtual: transações Pix liquidadas no SPI, diário desde nov/2020
    (Quantidade; Total em R$ mil; Média por transação em R$)

  RBA — tabelas estatísticas em CSV (rba.gov.au/statistics/tables/csv/)
    A1  Balance sheet — coluna "Notes on issue" (A$ milhões, semanal)
    C4  ATMs — saques em dinheiro (número e valor, mensal)

  World Bank — PIB nominal em moeda local (NY.GDP.MKTP.CN, anual)
    para calcular moeda em circulação como % do PIB nos dois países.

Saídas:
  data/raw/bcb_sgs_{codigo}_{nome}.csv
  data/raw/rba_a1_balance_sheet.csv, data/raw/rba_c4_atm.csv
  data/processed/pilot_br_au_monthly.csv  (painel mensal)
  data/processed/pilot_br_au_annual.csv   (painel anual, CIC % PIB)
  data/figures/br_au_cic_pct_gdp.png      (comparação Brasil × Austrália)
"""
import io
import os
from datetime import date

import numpy as np
import pandas as pd
import requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAW = "data/raw"
PROC = "data/processed"
FIG = "data/figures"
for d in (RAW, PROC, FIG):
    os.makedirs(d, exist_ok=True)

HDRS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TCC-ST research pipeline"}
INICIO = "01/01/2000"

# =============================================================================
# 1. BCB — API SGS
# =============================================================================
SERIES_BCB = {
    1788:  ("papel_moeda_circulacao_brl_mil", "Papel-moeda em circulação (R$ mil)"),
    1786:  ("base_monetaria_brl_mil", "Base monetária restrita (R$ mil)"),
    4382:  ("pib_12m_brl_mi", "PIB acumulado 12 meses (R$ milhões)"),
    433:   ("ipca_var_mensal_pct", "IPCA variação mensal (%)"),
}


def fetch_sgs(codigo: int) -> pd.Series:
    """Baixa uma série SGS completa (JSON) e devolve Series indexada por mês."""
    url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
           f"?formato=json&dataInicial={INICIO}")
    r = requests.get(url, headers=HDRS, timeout=60)
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df.set_index("data")["valor"]


print("=" * 70)
print("1. BCB — API SGS")
print("=" * 70)
bcb = {}
for codigo, (nome, desc) in SERIES_BCB.items():
    s = fetch_sgs(codigo)
    bcb[nome] = s
    out = f"{RAW}/bcb_sgs_{codigo}_{nome}.csv"
    s.rename(nome).to_csv(out)
    print(f"  ✓ SGS {codigo:<6d} {desc:<45s} {len(s):4d} obs "
          f"({s.index.min():%Y-%m} a {s.index.max():%Y-%m}) → {out}")

# -----------------------------------------------------------------------------
# Pix — API SPI/Olinda (diário desde nov/2020), agregado para mensal
# -----------------------------------------------------------------------------
print("\n  Pix (SPI/Olinda, diário → mensal)")
url_pix = ("https://olinda.bcb.gov.br/olinda/servico/SPI/versao/v1/odata/"
           "PixLiquidadosAtual?$format=json&$top=100000")
r = requests.get(url_pix, headers=HDRS, timeout=120)
r.raise_for_status()
pix = pd.DataFrame(r.json()["value"])
pix["Data"] = pd.to_datetime(pix["Data"])
pix = pix.sort_values("Data").set_index("Data")
pix.to_csv(f"{RAW}/bcb_spi_pix_liquidados_diario.csv")
pix_m = pd.DataFrame({
    "pix_qtd_transacoes": pix["Quantidade"].resample("ME").sum(),
    "pix_valor_brl_mil": pix["Total"].resample("ME").sum(),
})
bcb["pix_qtd_transacoes"] = pix_m["pix_qtd_transacoes"]
bcb["pix_valor_brl_mil"] = pix_m["pix_valor_brl_mil"]
print(f"  ✓ Pix: {len(pix)} dias ({pix.index.min():%Y-%m-%d} a {pix.index.max():%Y-%m-%d}) "
      f"→ {len(pix_m)} meses → {RAW}/bcb_spi_pix_liquidados_diario.csv")

# =============================================================================
# 2. RBA — tabelas CSV
# =============================================================================
print("\n" + "=" * 70)
print("2. RBA — tabelas estatísticas")
print("=" * 70)


def fetch_rba(tabela: str) -> pd.DataFrame:
    """Baixa uma tabela CSV do RBA. O cabeçalho real ('Title') varia de linha."""
    url = f"https://www.rba.gov.au/statistics/tables/csv/{tabela}-data.csv"
    r = requests.get(url, headers=HDRS, timeout=60)
    r.raise_for_status()
    linhas = r.text.splitlines()
    header_idx = next(i for i, ln in enumerate(linhas) if ln.startswith("Title,"))
    df = pd.read_csv(io.StringIO("\n".join(linhas[header_idx:])))
    df = df.rename(columns={"Title": "date"})
    df["date"] = pd.to_datetime(df["date"], format="mixed", dayfirst=True, errors="coerce")
    df = df.dropna(subset=["date"]).set_index("date")
    df = df.apply(pd.to_numeric, errors="coerce")
    return df


# A1 — Notes on issue (semanal, A$ milhões)
a1 = fetch_rba("a1")
a1.to_csv(f"{RAW}/rba_a1_balance_sheet.csv")
notes_col = next(c for c in a1.columns if "Notes on issue" in c)
au_notes = a1[notes_col].dropna()
# agregação mensal: último valor da semana dentro do mês
au_notes_m = au_notes.resample("ME").last().rename("au_notes_on_issue_aud_mi")
print(f"  ✓ A1 Notes on issue: {len(au_notes)} obs semanais "
      f"({au_notes.index.min():%Y-%m} a {au_notes.index.max():%Y-%m})")

# C4 — saques em ATM (mensal)
c4 = fetch_rba("c4")
c4.to_csv(f"{RAW}/rba_c4_atm.csv")
c4_num_col = next(c for c in c4.columns if c.startswith("Total number of cash withdrawals"))
c4_val_col = next(c for c in c4.columns if c.startswith("Total value of cash withdrawals"))
au_atm = c4[[c4_num_col, c4_val_col]].dropna(how="all")
au_atm.columns = ["au_atm_saques_mil", "au_atm_saques_aud_mi"]
au_atm = au_atm.resample("ME").last()
print(f"  ✓ C4 ATM: {len(au_atm)} obs mensais "
      f"({au_atm.index.min():%Y-%m} a {au_atm.index.max():%Y-%m})")

# =============================================================================
# 3. World Bank — PIB nominal em moeda local (anual, para razão CIC/PIB)
# =============================================================================
print("\n" + "=" * 70)
print("3. World Bank — PIB nominal (moeda local)")
print("=" * 70)


def fetch_wb_gdp_lcu(iso3: str, tentativas: int = 4) -> pd.Series:
    url = (f"https://api.worldbank.org/v2/country/{iso3}/indicator/NY.GDP.MKTP.CN"
           f"?format=json&date=2000:2025&per_page=100")
    ultimo_erro = None
    for i in range(tentativas):
        try:
            r = requests.get(url, headers=HDRS, timeout=90)
            r.raise_for_status()
            dados = r.json()[1]
            s = pd.Series({int(d["date"]): d["value"] for d in dados if d["value"] is not None})
            return s.sort_index()
        except requests.RequestException as e:
            ultimo_erro = e
            espera = 5 * (i + 1)
            print(f"    ⚠ tentativa {i+1}/{tentativas} falhou ({e.__class__.__name__}), "
                  f"aguardando {espera}s")
            import time
            time.sleep(espera)
    raise ultimo_erro


gdp_br = fetch_wb_gdp_lcu("BRA")  # R$ correntes
gdp_au = fetch_wb_gdp_lcu("AUS")  # A$ correntes
print(f"  ✓ PIB Brasil (R$):    {gdp_br.index.min()}–{gdp_br.index.max()}")
print(f"  ✓ PIB Austrália (A$): {gdp_au.index.min()}–{gdp_au.index.max()}")

# =============================================================================
# 4. PAINEL MENSAL
# =============================================================================
print("\n" + "=" * 70)
print("4. PAINEL MENSAL Brasil × Austrália")
print("=" * 70)

mensal = pd.DataFrame(index=pd.date_range("2000-01-31", date.today(), freq="ME"))
for nome, s in bcb.items():
    mensal[f"br_{nome}"] = s.resample("ME").last()
mensal = mensal.join(au_notes_m).join(au_atm)

# CIC % do PIB — mensal para o Brasil (PIB 12m disponível mensalmente no SGS)
mensal["br_cic_pct_gdp"] = (
    mensal["br_papel_moeda_circulacao_brl_mil"] / 1000.0  # → R$ milhões
    / mensal["br_pib_12m_brl_mi"] * 100.0
)

mensal = mensal.dropna(how="all")
mensal.index.name = "date"
mensal.to_csv(f"{PROC}/pilot_br_au_monthly.csv")
print(f"  ✓ {PROC}/pilot_br_au_monthly.csv — {mensal.shape[0]} meses × {mensal.shape[1]} colunas")

# =============================================================================
# 5. PAINEL ANUAL — CIC % PIB comparável
# =============================================================================
anual = pd.DataFrame({
    "br_cic_brl_mi": (bcb["papel_moeda_circulacao_brl_mil"] / 1000.0)
                     .resample("YE").last().rename(lambda d: d.year),
    "au_cic_aud_mi": au_notes.resample("YE").last().rename(lambda d: d.year),
})
anual["br_gdp_brl_mi"] = gdp_br / 1e6
anual["au_gdp_aud_mi"] = gdp_au / 1e6
anual["br_cic_pct_gdp"] = anual["br_cic_brl_mi"] / anual["br_gdp_brl_mi"] * 100
anual["au_cic_pct_gdp"] = anual["au_cic_aud_mi"] / anual["au_gdp_aud_mi"] * 100
anual.index.name = "year"
anual.to_csv(f"{PROC}/pilot_br_au_annual.csv")
print(f"  ✓ {PROC}/pilot_br_au_annual.csv — {anual.shape[0]} anos")

# =============================================================================
# 6. FIGURA — Brasil × Austrália, CIC % do PIB
# =============================================================================
plot_df = anual[["br_cic_pct_gdp", "au_cic_pct_gdp"]].dropna(how="all")
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(plot_df.index, plot_df["br_cic_pct_gdp"], "-o", ms=3.5,
        color="#1a9850", label="Brasil — papel-moeda em circulação (BCB)")
ax.plot(plot_df.index, plot_df["au_cic_pct_gdp"], "-s", ms=3.5,
        color="#2166ac", label="Austrália — notes on issue (RBA)")
ax.axvline(2020.9, color="#888", ls="--", lw=1)
ax.annotate("Pix (nov/2020)", xy=(2020.9, ax.get_ylim()[1] * 0.95),
            fontsize=8, color="#555", ha="right", rotation=90, va="top")
ax.axvline(2023.45, color="#c0392b", ls="--", lw=1)
ax.annotate("Fusão Armaguard-Prosegur\naprovada (jun/2023)", xy=(2023.45, ax.get_ylim()[1] * 0.55),
            fontsize=8, color="#c0392b", ha="right", va="top", rotation=90)
ax.set_xlabel("Ano")
ax.set_ylabel("Moeda em circulação (% do PIB nominal)")
ax.set_title("Uso de dinheiro em espécie: Brasil × Austrália (benchmark)",
             fontsize=13, fontweight="bold")
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(f"{FIG}/br_au_cic_pct_gdp.png", dpi=150, bbox_inches="tight")
plt.close()
print(f"  ✓ {FIG}/br_au_cic_pct_gdp.png")

# =============================================================================
# 7. RESUMO
# =============================================================================
print("\n" + "=" * 70)
print("RESUMO")
print("=" * 70)
ult = anual.dropna(subset=["br_cic_pct_gdp", "au_cic_pct_gdp"]).iloc[-1]
print(f"Último ano com dados completos: {int(ult.name)}")
print(f"  Brasil:    CIC = {ult['br_cic_pct_gdp']:.2f}% do PIB")
print(f"  Austrália: CIC = {ult['au_cic_pct_gdp']:.2f}% do PIB")
pix = mensal["br_pix_qtd_transacoes"].dropna()
if len(pix):
    print(f"Pix: {pix.iloc[-1]/1e6:.0f} mi transações/mês em {pix.index[-1]:%Y-%m} "
          f"(início nov/2020)")
atm = mensal["au_atm_saques_aud_mi"].dropna()
print(f"Saques ATM Austrália: A$ {atm.iloc[-1]:.0f} mi em {atm.index[-1]:%Y-%m} "
      f"(pico: A$ {atm.max():.0f} mi em {atm.idxmax():%Y-%m})")
print("=" * 70)
