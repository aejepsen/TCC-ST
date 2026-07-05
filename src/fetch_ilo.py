"""
fetch_ilo.py — Coleta de indicadores de informalidade da economia
via ILOStat SDMX API (International Labour Organization).

A informalidade é uma feature contextual crítica: economias com alta
proporção de trabalho informal tendem a ter maior demanda por dinheiro
físico, já que transações informais raramente usam meios eletrônicos.

API: SDMX REST em https://api.ilo.org/sdmx/data/

=== ESTRUTURA DA REQUISIÇÃO ===

GET https://api.ilo.org/sdmx/data/{dataflow}/{version}/{key}/{provider}
    ?startPeriod=2000&endPeriod=2023&format=jsondata

Dataflow principal:
  ILO,DF_SDG_0831_SEX_ECO_RT_A  — SDG Indicator 8.3.1:
    "Proportion of informal employment in total employment, by sex and sector"

Dimensões na chave SDMX (separadas por "."):
  FREQ        A = Annual
  REF_AREA    Código ISO-3166 alpha-2 do país (ex: BR, DE, AU)
  SEX         SEX_T = Total (ambos os sexos)
  CLASSIF     ECO_AGGREGATE_TOTAL = Todos os setores econômicos
  UNIT        RT = Rate (percentual)
  TIME        (não incluso na key, vai nos query params)

=== ESTRUTURA DA RESPOSTA ===
SDMX-JSON:
{
  "header": {"id": "...", "prepared": "..."},
  "dataSets": [{
    "series": {
      "0:0:0:0": {
        "observations": {
          "0": [42.5],    // % de informalidade para o ano no índice 0
          "1": [43.1],
          ...
        }
      }
    }
  }],
  "structure": {
    "dimensions": {
      "series": [
        {"id": "FREQ",      "values": [{"id": "A", "name": "Annual"}]},
        {"id": "REF_AREA",  "values": [{"id": "BR", "name": "Brazil"}]},
        {"id": "SEX",       "values": [{"id": "SEX_T", "name": "Total"}]},
        {"id": "CLASSIF",   "values": [{"id": "ECO_AGGREGATE_TOTAL"}]}
      ],
      "observation": [
        {"id": "TIME_PERIOD", "values": [{"id": "2023"}, {"id": "2022"}, ...]}
      ]
    }
  }
}

Notas importantes:
  - Nem todos os países têm dados anuais de informalidade.
  - Países desenvolvidos (DEU, AUS, PRT, ESP) tipicamente não reportam
    informalidade via ILO, pois o fenômeno é residual.
  - Para esses, a feature pode ser imputada como ~2–5% ou zero.
  - A ILO atualiza o SDG 8.3.1 com periodicidade variável (depende das
    pesquisas domiciliares de cada país).
"""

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


# ── Mapeamento ISO alpha-3 → ISO alpha-2 (ILO usa alpha-2) ────────────
ISO3_TO_ISO2: Dict[str, str] = {
    "BRA": "BR", "ARG": "AR", "CHL": "CL", "COL": "CO",
    "PER": "PE", "URY": "UY", "ECU": "EC", "PRY": "PY",
    "BOL": "BO", "VEN": "VE", "GUY": "GY", "SUR": "SR",
    "PAN": "PA", "CRI": "CR", "GTM": "GT", "SLV": "SV",
    "HND": "HN", "NIC": "NI", "DOM": "DO",
    "PRT": "PT", "ESP": "ES", "DEU": "DE", "AUS": "AU",
}


def build_ilo_key(
    freq: str = "A",
    sex: str = "SEX_T",
    classif: str = "ECO_AGGREGATE_TOTAL",
    unit: str = "RT",
) -> str:
    """
    Constrói a parte fixa da chave SDMX para o ILOStat SDG 8.3.1.

    Exemplo: "A..SEX_T.ECO_AGGREGATE_TOTAL.RT"
      A      — frequência anual
      (vazio)— posição do REF_AREA, preenchida na URL completa
      SEX_T  — total ambos os sexos
      ECO_AGGREGATE_TOTAL — todos os setores
      RT     — rate (percentual)

    Na URL completa, o país é inserido na segunda posição:
      ILO,DF_SDG_0831_SEX_ECO_RT_A/1.0/A.BR.SEX_T.ECO_AGGREGATE_TOTAL.RT/all
    """
    return f"{freq}.{sex}.{classif}.{unit}"


def fetch_ilo_informality(
    paises: Optional[List[str]] = None,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> pd.DataFrame:
    """
    Coleta o percentual de informalidade no emprego (SDG 8.3.1)
    para cada país via ILOStat SDMX API.

    Para cada país, uma requisição:
      GET https://api.ilo.org/sdmx/data/ILO,DF_SDG_0831_SEX_ECO_RT_A/1.0/{key}/all
          ?startPeriod=2000&endPeriod=2023&format=jsondata

    Onde key = "A.{iso2}.SEX_T.ECO_AGGREGATE_TOTAL.RT"

    Headers:
      Accept: application/vnd.sdmx.data+json;version=2.0.0
    """
    if paises is None:
        paises = ALL_COUNTRIES

    paises_validos = [p for p in paises if p in ISO3_TO_ISO2]
    if len(paises_validos) < len(paises):
        faltantes = set(paises) - set(paises_validos)
        print(f"  ⚠ Códigos ISO-2 não encontrados para: {faltantes}")

    print("=" * 60)
    print("COLETA: ILO — Informal Employment (SDG 8.3.1)")
    print(f"  Países: {len(paises_validos)}  |  Período: {ano_inicio}–{ano_fim}")
    print("=" * 60)

    todos_registros: List[Dict[str, Any]] = []
    dataflow = "ILO,DF_SDG_0831_SEX_ECO_RT_A"

    for iso3 in paises_validos:
        iso2 = ISO3_TO_ISO2[iso3]
        nome = COUNTRY_NAMES.get(iso3, iso3)
        key = f"A.{iso2}.SEX_T.ECO_AGGREGATE_TOTAL.RT"
        url = (
            f"https://api.ilo.org/sdmx/data/{dataflow}/1.0/{key}/all"
            f"?startPeriod={ano_inicio}&endPeriod={ano_fim}&format=jsondata"
        )

        print(f"\n  [{iso3}] {nome}")
        print(f"    → GET .../data/{dataflow}/1.0/{key}/all?startPeriod={ano_inicio}&...")

        try:
            headers = {
                "Accept": "application/vnd.sdmx.data+json;version=2.0.0",
                "User-Agent": "TCC-ST-CashUsage/1.0 (aejepsen@usp.br)",
            }
            resp = requests.get(url, headers=headers, timeout=30)

            if resp.status_code == 404:
                print(f"    ⚠ País sem dados de informalidade no ILO (comum "
                      f"para economias desenvolvidas). Imputar ~2-5%.")
                # Registrar como NaN — será tratado no pipeline de features
                todos_registros.append({
                    "iso3": iso3,
                    "year": None,
                    "informality_pct": None,
                    "nota": "Sem cobertura ILO — imputar valor baixo (~2-5%)",
                    "source": "ILO SDG 8.3.1 (sem dados)",
                })
                continue

            if resp.status_code != 200:
                print(f"    ⚠ HTTP {resp.status_code}")
                continue

            data = resp.json()
            registros_pais = _parse_ilo_sdmx(data, iso3, nome)

            if registros_pais:
                todos_registros.extend(registros_pais)
                # Último ano disponível
                anos = sorted(r["year"] for r in registros_pais)
                print(f"    ✓ {len(registros_pais)} anos ({anos[0]}–{anos[-1]})")
            else:
                print(f"    ⚠ Resposta recebida mas sem observações parseadas")

        except requests.exceptions.RequestException as e:
            print(f"    ✗ Erro de rede: {e}")
        except Exception as e:
            print(f"    ✗ Erro: {e}")

        time.sleep(0.3)

    df = pd.DataFrame(todos_registros)

    # Separar registros com dados vs sem dados
    df_com_dados = df[df["year"].notna()].copy()
    df_sem_dados = df[df["year"].isna()].copy()

    if not df_com_dados.empty:
        df_com_dados["year"] = df_com_dados["year"].astype(int)
        df_com_dados["country"] = df_com_dados["iso3"].map(COUNTRY_NAMES)
        df_com_dados["bloco"] = df_com_dados["iso3"].map(BLOCO_POR_PAIS)
        df_com_dados = df_com_dados.sort_values(["iso3", "year"]).reset_index(drop=True)

    print(f"\n  ✓ Com dados: {len(df_com_dados)} obs, "
          f"{df_com_dados['iso3'].nunique() if not df_com_dados.empty else 0} países")
    print(f"  ⚠ Sem cobertura: {len(df_sem_dados)} países")

    return df_com_dados


def _parse_ilo_sdmx(
    data: dict,
    iso3: str,
    country_name: str,
) -> List[Dict[str, Any]]:
    """
    Extrai observações de uma resposta SDMX-JSON da ILO.

    A estrutura é análoga à do BIS, mas com dimensões diferentes:
      - series dimensions: FREQ, REF_AREA, SEX, CLASSIF, UNIT
      - observation dimension: TIME_PERIOD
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

                valor = obs_value[0] if isinstance(obs_value, list) else obs_value

                if valor is not None:
                    registros.append({
                        "iso3": iso3,
                        "year": int(year_str),
                        "informality_pct": float(valor),
                        "indicator": "SDG 8.3.1 — Informal employment (% of total)",
                        "source": "ILOStat SDMX",
                    })
    except Exception as e:
        print(f"      (parse error: {e})")

    return registros


def get_ilo_coverage_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Retorna resumo de cobertura: quantos anos cada país tem.
    """
    if df.empty:
        return pd.DataFrame()
    summary = df.groupby("iso3").agg(
        country=("country", "first"),
        bloco=("bloco", "first"),
        anos_disponiveis=("year", "nunique"),
        ano_min=("year", "min"),
        ano_max=("year", "max"),
        informalidade_media=("informality_pct", "mean"),
    ).reset_index(drop=True)
    return summary


# =============================================================================
# EXECUÇÃO DIRETA
# =============================================================================
if __name__ == "__main__":
    df_ilo = fetch_ilo_informality()

    if not df_ilo.empty:
        print("\n" + "=" * 60)
        print("AMOSTRA ILO — Informalidade")
        print("=" * 60)
        print(df_ilo.head(15).to_string())

        print("\n" + "=" * 60)
        print("COBERTURA POR PAÍS")
        print("=" * 60)
        summary = get_ilo_coverage_summary(df_ilo)
        print(summary.to_string(index=False))
