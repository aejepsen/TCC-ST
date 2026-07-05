"""
fetch_bis.py — Coleta de Moeda em Circulação (Currency in Circulation)
via BIS Statistics API (SDMX-JSON).

O BIS (Bank for International Settlements) publica no "Red Book" do CPMI
(Committee on Payments and Market Infrastructures) estatísticas de meios de
pagamento para ~25 países, incluindo a série "Currency in circulation outside
banks" — que é o TARGET do modelo preditivo.

API: SDMX-JSON REST v2 em https://stats.bis.org/api/v2/

=== ESTRUTURA DA REQUISIÇÃO ===

GET https://stats.bis.org/api/v2/data/CPMI,1.0/{freq}.{pais}.{ajuste}.{instrumento}.{unidade}.{contraparte}.{setor}/all
    ?startPeriod=2000&endPeriod=2023&format=jsondata

Dimensões SDMX (cada letra é uma posição na key):
  freq          D = Annual (anual) | Q = Quarterly
  pais          Código BIS de 2 letras (difere do ISO em alguns casos):
                     BR=Brasil, AR=Argentina, CL=Chile, CO=Colômbia,
                     PE=Peru, UY=Uruguai, MX=México, DE=Alemanha,
                     ES=Espanha, PT=Portugal, AU=Austrália, etc.
  ajuste        D = Unadjusted (não-ajustado sazonalmente)
  instrumento   B0E1 = Currency in circulation outside banks
                     B0KN = Transferable deposits
                     B1KN = Other deposits
  unidade       4 = Original currency unit
  contraparte   N = All counterparties
  setor         M = All sectors

=== ESTRUTURA DA RESPOSTA ===
SDMX-JSON:
{
  "header": {"id": "...", "prepared": "2025-01-15T..."},
  "dataSets": [{
    "series": {
      "0:0:0:0:0:0:0": {
        "observations": {
          "0": [2023.5],   // índice 0 = ano 2023, valor 2023.5 (bilhões)
          "1": [1918.2],   // índice 1 = ano 2022
          ...
        }
      }
    }
  }],
  "structure": {
    "dimensions": {
      "series": [
        {"id": "FREQ",       "values": [{"id": "A", "name": "Annual"}]},
        {"id": "REF_AREA",   "values": [{"id": "BR", "name": "Brazil"}]},
        {"id": "ADJUSTMENT", "values": [{"id": "N", "name": "..."}]},
        ...
      ],
      "observation": [
        {"id": "TIME_PERIOD", "values": [{"id": "2023"}, {"id": "2022"}, ...]}
      ]
    }
  }
}

Nota: A cobertura de países do BIS é limitada (~25 países do CPMI).
Para países não cobertos, recomenda-se buscar dados de bancos centrais locais
ou usar o indicador FM.LBL.BMNY.CN do World Bank como proxy.
"""

import json
import time
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

from config import (
    ALL_COUNTRIES,
    ANO_FIM,
    ANO_INICIO,
    BLOCO_POR_PAIS,
    COUNTRY_NAMES,
)


# ── Mapeamento ISO-3166 alpha-3 → código BIS de 2 letras ─────────────
# O BIS usa códigos próprios. A maioria coincide com ISO alpha-2, mas há exceções.
ISO3_TO_BIS: Dict[str, str] = {
    "BRA": "BR", "ARG": "AR", "CHL": "CL", "COL": "CO",
    "PER": "PE", "URY": "UY",    # BIS não cobre ECU, PRY, BOL, VEN, GUY, SUR
    "PAN": "PA", "CRI": "CR", "GTM": "GT", "DOM": "DO",
    # SLV, HND, NIC = não cobertos
    "PRT": "PT", "ESP": "ES", "DEU": "DE", "AUS": "AU",
}

# Países efetivamente disponíveis no CPMI Red Book
BIS_COUNTRIES_AVAILABLE = list(ISO3_TO_BIS.keys())

# Países que NÃO estão no BIS e precisam de proxy (World Bank FM.LBL.BMNY.CN)
BIS_UNCOVERED = [c for c in ALL_COUNTRIES if c not in BIS_COUNTRIES_AVAILABLE]


def build_cpmi_key(
    pais_bis: str,
    freq: str = "A",
    ajuste: str = "N",
    instrumento: str = "B0E1",
    unidade: str = "4",
    contraparte: str = "N",
    setor: str = "M",
) -> str:
    """
    Constrói a chave SDMX para consulta ao CPMI Red Book.

    Exemplo: "A.BR.N.B0E1.4.N.M"
      A    — frequência anual
      BR   — Brasil
      N    — sem ajuste sazonal
      B0E1 — Currency in circulation outside banks
      4    — unidade monetária original
      N    — todas as contrapartes
      M    — todos os setores
    """
    return f"{freq}.{pais_bis}.{ajuste}.{instrumento}.{unidade}.{contraparte}.{setor}"


def fetch_bis_currency_circulation(
    paises: Optional[List[str]] = None,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> pd.DataFrame:
    """
    Coleta "Currency in circulation outside banks" para cada país coberto
    pelo CPMI Red Book via BIS SDMX-JSON API v2.

    Para cada país, uma requisição separada é feita (o BIS não permite
    múltiplos países em uma única chamada SDMX).

    Cada request:
      GET https://stats.bis.org/api/v2/data/CPMI,1.0/{key}/all
          ?startPeriod=2000&endPeriod=2023&format=jsondata

    Headers:
      Accept: application/vnd.sdmx.data+json
    """
    if paises is None:
        paises = BIS_COUNTRIES_AVAILABLE
    else:
        paises = [p for p in paises if p in BIS_COUNTRIES_AVAILABLE]

    print("=" * 60)
    print("COLETA: BIS — Currency in Circulation (CPMI Red Book)")
    print(f"  Países cobertos: {len(paises)}  |  Não cobertos: {len(BIS_UNCOVERED)}")
    print(f"  Período: {ano_inicio}–{ano_fim}")
    print("=" * 60)

    todos_registros: List[Dict[str, Any]] = []

    for iso3 in paises:
        pais_bis = ISO3_TO_BIS[iso3]
        nome = COUNTRY_NAMES.get(iso3, iso3)
        key = build_cpmi_key(pais_bis)
        url = (
            f"https://stats.bis.org/api/v2/data/CPMI,1.0/{key}/all"
            f"?startPeriod={ano_inicio}&endPeriod={ano_fim}&format=jsondata"
        )

        print(f"\n  [{iso3}] {nome}")
        print(f"    → GET .../data/CPMI,1.0/{key}/all?startPeriod={ano_inicio}&...")

        try:
            headers = {
                "Accept": "application/vnd.sdmx.data+json;version=2.0.0",
                "User-Agent": "TCC-ST-CashUsage/1.0 (aejepsen@usp.br)",
            }
            resp = requests.get(url, headers=headers, timeout=30)

            if resp.status_code != 200:
                print(f"    ⚠ HTTP {resp.status_code}: país pode não estar no Red Book")
                continue

            data = resp.json()

            # Parse SDMX-JSON
            registros_pais = _parse_sdmx_response(data, iso3, nome, key)
            if registros_pais:
                todos_registros.extend(registros_pais)
                print(f"    ✓ {len(registros_pais)} anos coletados")
            else:
                print(f"    ⚠ Nenhuma observação encontrada")

        except requests.exceptions.RequestException as e:
            print(f"    ✗ Erro de rede: {e}")
        except json.JSONDecodeError as e:
            print(f"    ✗ Erro ao parsear JSON: {e}")
        except Exception as e:
            print(f"    ✗ Erro inesperado: {e}")

        time.sleep(0.3)  # rate-limit

    df = pd.DataFrame(todos_registros)

    if df.empty:
        print("\n  ⚠ Nenhum dado BIS coletado. "
              "Usar FM.LBL.BMNY.CN do World Bank como proxy.")
        return df

    df = df.sort_values(["iso3", "year"]).reset_index(drop=True)
    df["country"] = df["iso3"].map(COUNTRY_NAMES)
    df["bloco"] = df["iso3"].map(BLOCO_POR_PAIS)

    print(f"\n  ✓ DataFrame BIS: {df.shape[0]} linhas × {df.shape[1]} colunas")
    print(f"  Países únicos: {df['iso3'].nunique()}")
    return df


def _parse_sdmx_response(
    data: dict,
    iso3: str,
    country_name: str,
    key: str,
) -> List[Dict[str, Any]]:
    """
    Extrai observações de uma resposta SDMX-JSON do BIS.

    A estrutura é:
      dataSets[0].series["0:0:..."] → dict com "observations"
      structure.dimensions.observation[] → mapeia índices para anos

    Cada observation tem o formato:
      "índice_do_ano": [valor, flags...]

    O índice do ano referencia structure.dimensions.observation[0].values[índice]
    """
    registros = []

    try:
        datasets = data.get("dataSets", [])
        if not datasets:
            return registros

        series_dict = datasets[0].get("series", {})
        structure = data.get("structure", {})

        # Mapear índices de observação → anos
        obs_dims = structure.get("dimensions", {}).get("observation", [])
        time_dim = next((d for d in obs_dims if d.get("id") == "TIME_PERIOD"), None)
        if time_dim is None:
            return registros

        idx_to_year: Dict[int, str] = {}
        for i, val in enumerate(time_dim.get("values", [])):
            idx_to_year[i] = val.get("id", str(i))

        # Percorrer todas as séries
        for series_key, series_data in series_dict.items():
            observations = series_data.get("observations", {})
            for obs_idx_str, obs_value in observations.items():
                try:
                    obs_idx = int(obs_idx_str)
                except ValueError:
                    continue

                year_str = idx_to_year.get(obs_idx)
                if year_str is None:
                    continue

                # obs_value é uma lista: [valor, flags...]
                valor = obs_value[0] if isinstance(obs_value, list) else obs_value

                if valor is not None:
                    registros.append({
                        "iso3": iso3,
                        "year": int(year_str),
                        "currency_in_circulation": float(valor),
                        "instrument": "B0E1 — Currency outside banks",
                        "source": "BIS CPMI Red Book",
                    })
    except Exception as e:
        print(f"      (parse: {e})")

    return registros


def get_bis_uncovered_summary() -> pd.DataFrame:
    """
    Retorna DataFrame com países não cobertos pelo BIS e a recomendação
    de proxy para cada um.
    """
    rows = []
    for iso3 in BIS_UNCOVERED:
        rows.append({
            "iso3": iso3,
            "country": COUNTRY_NAMES.get(iso3, iso3),
            "bloco": BLOCO_POR_PAIS.get(iso3, "?"),
            "proxy_recomendado": "FM.LBL.BMNY.CN (Broad Money % PIB) — World Bank",
            "nota": "Buscar também em banco central local",
        })
    return pd.DataFrame(rows)


# =============================================================================
# EXECUÇÃO DIRETA
# =============================================================================
if __name__ == "__main__":
    df_bis = fetch_bis_currency_circulation()

    if not df_bis.empty:
        print("\n" + "=" * 60)
        print("AMOSTRA BIS — Currency in Circulation")
        print("=" * 60)
        print(df_bis.head(10).to_string())

    # Mostrar países não cobertos
    print("\n" + "=" * 60)
    print("PAÍSES NÃO COBERTOS PELO BIS CPMI")
    print("=" * 60)
    df_uncovered = get_bis_uncovered_summary()
    print(df_uncovered.to_string(index=False))
