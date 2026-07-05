"""
fetch_worldbank.py — Coleta de indicadores macroeconômicos, tecnológicos
e financeiros via World Bank API v2.

Usa dois métodos complementares:
  1. wbgapi (wrapper Python) — mais simples para extração rápida
  2. requests direto à REST API — para controle fino e documentação

Cada requisição é detalhada em docstring para rastreabilidade completa.
"""

import time
from typing import Dict, List, Optional

import pandas as pd
import requests
import wbgapi as wb

from config import (
    ALL_COUNTRIES,
    ANO_FIM,
    ANO_INICIO,
    COUNTRY_NAMES,
    INDICADORES,
    WB_API_BASE,
)


# =============================================================================
# MÉTODO 1: Via wbgapi (recomendado para uso principal)
# =============================================================================
def fetch_worldbank_wbgapi(
    paises: List[str] = ALL_COUNTRIES,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> pd.DataFrame:
    """
    Coleta todos os indicadores do catálogo via wbgapi.

    A biblioteca wbgapi abstrai a API REST do World Bank v2.
    Internamente, cada chamada equivale a:
      GET https://api.worldbank.org/v2/country/{iso3}/indicator/{codigo}
          ?format=json&per_page=500&date={ano_inicio}:{ano_fim}

    Parâmetros da requisição:
      - per_page: 500 (máximo permitido, evita paginação para 23 anos)
      - format: json — retorna [metadata, data[]]
      - date: range "2000:2023"

    Estrutura da resposta JSON:
      [
        {  # metadata
          "page": 1, "pages": 1, "per_page": 500,
          "sourceid": "2", "lastupdated": "2025-07-01"
        },
        [  # array de observações
          {
            "indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"},
            "country":  {"id": "BR", "value": "Brazil"},
            "countryiso3code": "BRA",
            "date": "2023",
            "value": 2173665634912.34,   # float ou null se dado ausente
            "unit": "", "obs_status": "", "decimal": 0
          },
          ...
        ]
      ]
    """
    print("=" * 60)
    print("COLETA: World Bank API via wbgapi")
    print(f"  Países: {len(paises)}  |  Período: {ano_inicio}–{ano_fim}")
    print(f"  Indicadores: {len(INDICADORES)}")
    print("=" * 60)

    codigos = list(INDICADORES.keys())
    frames: List[pd.DataFrame] = []

    for codigo in codigos:
        ind = INDICADORES[codigo]
        print(f"\n  [{ind.categoria}] {ind.nome_curto} ({codigo})")
        print(f"    Fonte: {ind.fonte_primaria}")

        try:
            # wbgapi.data.DataFrame é equivalente a:
            # GET {WB_API_BASE}/country/all/indicator/{codigo}
            #     ?format=json&per_page=500&date={ano_inicio}:{ano_fim}
            df_wb = wb.data.DataFrame(
                series=codigo,
                economy=paises,
                time=range(ano_inicio, ano_fim + 1),
                skipBlanks=True,
            )

            if df_wb.empty:
                print(f"    ⚠ Nenhum dado retornado.")
                continue

            # wbgapi retorna colunas no formato "YR2023" — converter para long
            df_wb = df_wb.reset_index()
            df_long = df_wb.melt(
                id_vars=["economy"],
                var_name="year",
                value_name=ind.nome_curto,
            )
            df_long["year"] = (
                df_long["year"]
                .astype(str)
                .str.replace("YR", "")
                .astype(int)
            )
            df_long.rename(columns={"economy": "iso3"}, inplace=True)
            df_long["country"] = df_long["iso3"].map(COUNTRY_NAMES)
            df_long["bloco"] = df_long["iso3"].map(
                lambda x: (
                    "America do Sul" if x in ["BRA","ARG","CHL","COL","PER","URY","ECU","PRY","BOL","VEN","GUY","SUR"]
                    else "America Central" if x in ["PAN","CRI","GTM","SLV","HND","NIC","DOM"]
                    else "Europa & Oceania"
                )
            )
            df_long.set_index(["iso3", "year"], inplace=True)
            frames.append(df_long[[ind.nome_curto]])
            nao_nulos = df_long[ind.nome_curto].notna().sum()
            print(f"    ✓ {nao_nulos} observações coletadas")

        except Exception as e:
            print(f"    ✗ Erro: {e}")

    # Merge de todos os indicadores pelo índice (iso3, year)
    if not frames:
        raise RuntimeError("Nenhum indicador retornou dados.")

    master = pd.concat(frames, axis=1).reset_index()
    print(f"\n  ✓ DataFrame final: {master.shape[0]} linhas × {master.shape[1]} colunas")
    return master


# =============================================================================
# MÉTODO 2: Via requests direto (demonstração da API bruta)
# =============================================================================
def fetch_single_indicator_raw(
    codigo: str,
    paises: List[str] = ALL_COUNTRIES,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> pd.DataFrame:
    """
    Coleta UM indicador usando requisição HTTP direta à REST API do World Bank.

    Exemplo de requisição gerada:
      GET https://api.worldbank.org/v2/country/BRA;ARG;CHL/indicator/NY.GDP.MKTP.CD
          ?format=json&per_page=500&date=2000:2023

    Cabeçalhos enviados:
      - Accept: application/json
      - User-Agent: TCC-ST-CashUsage/1.0

    Essa função existe para documentar exatamente o que cada chamada contém.
    """
    ind = INDICADORES.get(codigo)
    if ind is None:
        raise KeyError(f"Indicador '{codigo}' não encontrado no catálogo. "
                       f"Disponíveis: {list(INDICADORES.keys())}")

    paises_str = ";".join(paises)  # WB aceita múltiplos países separados por ";"
    url = (
        f"{WB_API_BASE}/country/{paises_str}/indicator/{codigo}"
        f"?format=json&per_page=500&date={ano_inicio}:{ano_fim}"
    )

    print(f"\n  → GET {url[:120]}...")
    print(f"    Indicador: {ind.descricao[:100]}...")
    print(f"    Unidade:   {ind.unidade}")
    print(f"    Fonte:     {ind.fonte_primaria}")

    headers = {
        "Accept": "application/json",
        "User-Agent": "TCC-ST-CashUsage/1.0 (aejepsen@usp.br)",
    }

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()

    dados = resp.json()
    # dados[0] = metadata  |  dados[1] = lista de observações

    if not dados or len(dados) < 2:
        print("    ⚠ Resposta sem dados.")
        return pd.DataFrame()

    metadata = dados[0]
    observacoes = dados[1]

    print(f"    Páginas: {metadata.get('pages', 1)}  |  "
          f"Total de registros: {metadata.get('total', len(observacoes))}")
    print(f"    Última atualização: {metadata.get('lastupdated', 'N/A')}")

    registros = []
    for obs in observacoes:
        if obs.get("value") is not None:
            registros.append({
                "iso3": obs["countryiso3code"],
                "year": int(obs["date"]),
                ind.nome_curto: float(obs["value"]),
            })

    df = pd.DataFrame(registros)
    if not df.empty:
        df["country"] = df["iso3"].map(COUNTRY_NAMES)
        print(f"    ✓ {len(df)} observações válidas")

    return df


def demo_raw_api() -> None:
    """
    Demonstração — coleta GDP de 3 países via API bruta para exemplificar
    o formato exato de cada request.
    """
    print("\n" + "=" * 60)
    print("DEMO: Requisição bruta à World Bank REST API")
    print("=" * 60)

    for codigo in ["NY.GDP.MKTP.CD", "IT.NET.USER.ZS"]:
        df = fetch_single_indicator_raw(
            codigo=codigo,
            paises=["BRA", "DEU", "AUS"],
        )
        if not df.empty:
            print(df.head(3).to_string())
        time.sleep(0.5)  # rate-limit básico


# =============================================================================
# EXECUÇÃO DIRETA
# =============================================================================
if __name__ == "__main__":
    # Coleta principal via wbgapi
    df_master = fetch_worldbank_wbgapi()
    print("\n" + "=" * 60)
    print("AMOSTRA DO DATAFRAME FINAL")
    print("=" * 60)
    print(df_master.head(10).to_string())
    print(f"\nShape: {df_master.shape}")
    print(f"NaN por coluna:\n{df_master.isna().sum()}")

    # Demonstração da API bruta
    demo_raw_api()
