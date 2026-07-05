#!/usr/bin/env python3
"""
Coleta de dados de meios de pagamento — BIS CPMI Red Book (SDMX v2 API)

ABORDAGENS PARA APIs INACESSIVEIS:

1. ENCONTRAR A API INTERNA QUE O SPA CHAMA
   - Next.js SPAs renderizam no cliente, mas fazem fetch de APIs REST internas.
   - Use DevTools (Network tab) para ver endpoints /api/v0/... chamados.
   - Para o BIS: https://data.bis.org/api/v0/categories/CPMI_CT (confirmado, funciona!)

2. API SDMX ALTERNATIVA (confirmado, funciona!)
   - https://stats.bis.org/api/v2/structure/dataflow/BIS (lista dataflows)
   - https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CPMI_CASHLESS/1.0/A.{ISO2}.. (dados)

3. PLAYWRIGHT / PUPPETEER (headless browser)
   - npx playwright install chromium
   - Renderiza JavaScript e extrai dados de SPAs
   - Ideal para sites que nao expoem nenhuma API

4. DOWNLOAD MANUAL DO CSV
   - Acessar https://data.bis.org/topics/CPMI_CT/data
   - Selecionar filtros, Export, CSV, salvar localmente

FONTES DE MEIOS DE PAGAMENTO:
  BIS CPMI Red Book (WS_CPMI_CASHLESS):
    - cashless payment volumes/values by INSTRUMENT_TYPE
    - credit transfers, direct debits, card payments, cheques, e-money
  BIS CPMI Macro (WS_CPMI_MACRO):
    - currency in circulation (banknotes & coins)
  BIS CPMI Devices (WS_CPMI_DEVICES):
    - number of cards issued, POS terminals, ATMs
  World Bank FINDEX:
    - survey every 3 years (2011, 2014, 2017, 2021)
    - NOT annual time series
  Bancos Centrais Nacionais:
    - BCB (Brasil): PIX, TED, DOC via dadosabertos.bcb.gov.br
    - ECB (Europa): sdw.ecb.europa.eu
    - RBA (Australia): rba.gov.au
"""

import requests
import pandas as pd
import os
import time

# Paises CPMI cobertos no nosso escopo
# CPMI cobre ~27. Nao cobertos: BO, EC, GY, HN, NI, PA, PY, SR, UY, VE
PAISES_CPMI = {
    "BR": "Brasil", "AR": "Argentina", "CL": "Chile", "CO": "Colombia",
    "PE": "Peru", "CR": "Costa Rica", "GT": "Guatemala",
    "DO": "Rep. Dominicana", "SV": "El Salvador",
    "PT": "Portugal", "ES": "Espanha", "DE": "Alemanha", "AU": "Australia",
}
ISO2_TO_ISO3 = {
    "BR": "BRA", "AR": "ARG", "CL": "CHL", "CO": "COL", "PE": "PER",
    "CR": "CRI", "GT": "GTM", "DO": "DOM", "SV": "SLV",
    "PT": "PRT", "ES": "ESP", "DE": "DEU", "AU": "AUS",
}


def fetch_bis_sdmx(dataflow_id, country_iso2, timeout=15):
    """Obtem dados do BIS via SDMX v2 JSON API.
    Chave: A.{ISO2}..  (A=anual, ISO2=pais, ..=wildcards)
    """
    url = (
        f"https://stats.bis.org/api/v2/data/dataflow/BIS/{dataflow_id}/1.0/"
        f"A.{country_iso2}..?format=sdmx-json&dimensionAtObservation=AllDimensions"
    )
    headers = {"Accept": "application/json"}
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"    [{resp.status_code}] {country_iso2}: {resp.reason}")
            return None
    except requests.RequestException as e:
        print(f"    [ERR] {country_iso2}: {e}")
        return None


def _build_dimension_maps(structure):
    """Extrai mapeamentos indice->label de cada dimensao da estrutura SDMX.

    A chave de observacao '0:0:0:0:...' usa indices posicionais nas
    listas de valores de cada dimensao. Ex: [0]=Annual, [1]=Brazil, etc.
    """
    dims_info = []
    for dim in structure.get("dimensions", {}).get("observation", []):
        code_map = {}
        for idx, code_val in enumerate(dim.get("values", [])):
            # code_val['id'] = codigo SDMX ('A','BR','N', etc.)
            # code_val['name'] = label legivel ('Annual','Brazil','Number', etc.)
            code_map[str(idx)] = code_val.get("name", code_val.get("id", str(idx)))
        dims_info.append((dim["id"], dim["name"], code_map))
    return dims_info


def parse_sdmx_response(data, country_iso2):
    """Converte resposta SDMX-JSON em DataFrame.

    Com dimensionAtObservation=AllDimensions, os dados estao em
    dataSets[0].observations (dict), nao em series.
    Chave: '0:0:0:0:0:0:0:0:0:0:0:0:0' (13 dimensoes).
    Valor: array onde posicao [0] = valor medido.
    """
    ds = data.get("data", {}).get("dataSets", [{}])[0]
    structure = data.get("data", {}).get("structure", {})
    dims_info = _build_dimension_maps(structure)

    if not dims_info:
        print(f"    [WARN] sem estrutura de dimensoes")
        return pd.DataFrame()

    observations = ds.get("observations", {})
    rows = []

    for obs_key, obs_array in observations.items():
        # obs_key: "0:0:0:0:0:0:0:0:0:0:0:0:0"
        dim_values = obs_key.split(":")

        if len(dim_values) != len(dims_info):
            continue

        # Constroi dicionario de atributos
        row = {
            "country_iso2": country_iso2,
            "country_iso3": ISO2_TO_ISO3.get(country_iso2, country_iso2),
            "source": "BIS CPMI Red Book",
        }

        for i, (dim_id, dim_name, code_map) in enumerate(dims_info):
            code = dim_values[i]
            label = code_map.get(code, code)
            row[dim_id] = label

        # Extrai o valor (posicao 0 do array; demais posicoes sao status/decimais)
        raw_val = obs_array[0] if obs_array else None
        if raw_val is not None:
            row["value"] = float(raw_val)
            rows.append(row)

    return pd.DataFrame(rows)


def main():
    print("=" * 70)
    print("BIS CPMI Red Book — Meios de Pagamento (Cashless)")
    print("=" * 70)

    os.makedirs("data/raw", exist_ok=True)

    # Coletar WS_CPMI_CASHLESS e WS_CPMI_MACRO
    for dataflow_id, label in [
        ("WS_CPMI_CASHLESS", "pagamentos cashless"),
        ("WS_CPMI_MACRO", "moeda em circulacao"),
    ]:
        print(f"\n{'='*70}")
        print(f"Coletando {dataflow_id} ({label})...")
        print("=" * 70)

        all_dfs = []
        for iso2, nome in PAISES_CPMI.items():
            print(f"  {iso2} ({nome})...", end=" ", flush=True)
            data = fetch_bis_sdmx(dataflow_id, iso2)
            if data:
                df = parse_sdmx_response(data, iso2)
                if len(df) > 0:
                    df["dataflow"] = dataflow_id
                    all_dfs.append(df)
                    print(f"OK ({len(df)} rows)")
                else:
                    print("sem dados")
            else:
                print("sem dados")
            time.sleep(0.3)

        if all_dfs:
            df_all = pd.concat(all_dfs, ignore_index=True)
            tag = dataflow_id.lower().replace("ws_cpmi_", "")
            print(f"\n  Consolidado: {len(df_all)} linhas, "
                  f"{df_all['country_iso2'].nunique()} paises")
            print(f"  Periodo: {df_all['TIME_PERIOD'].min()} - "
                  f"{df_all['TIME_PERIOD'].max()}")
            print(f"  Colunas: {list(df_all.columns)}")

            csv_path = f"data/raw/bis_{tag}.csv"
            pq_path = f"data/raw/bis_{tag}.parquet"
            df_all.to_csv(csv_path, index=False)
            df_all.to_parquet(pq_path, index=False, compression="snappy")
            print(f"  {csv_path}")
            print(f"  {pq_path}")

            # Amostra
            print(f"\n  Amostra (primeiras 5 linhas):")
            print(df_all.head(5).to_string())

    print("\n" + "=" * 70)
    print("COLETA CONCLUIDA")
    print("=" * 70)


if __name__ == "__main__":
    main()
