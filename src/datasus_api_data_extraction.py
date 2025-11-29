import requests
import pandas as pd
import json
import time
import os
from tqdm import tqdm

# API DATASUS, DISPONÍVEL EM: https://opendatasus.saude.gov.br/dataset/notificacoes-de-sindrome-gripal-api-elasticsearch/resource/aade6e13-0697-472b-8e5f-4f58144fe24f

BASE_URL = "https://elasticsearch-saps.saude.gov.br/desc-esus-notifica-estado-pe/_search"
SCROLL_URL = "https://elasticsearch-saps.saude.gov.br/_search/scroll"

USER = "user-public-notificacoes"
PASS = "Za4qNXdyQNSa9YaA"

BATCH = 10000
SCROLL_TIME = "2m"

# Pasta final 
OUTPUT = r"C:\Users\janei\Downloads\covid-pipeline\data\datasus"
os.makedirs(OUTPUT, exist_ok=True)

# ANOS A EXTRAIR
YEARS = [2020, 2021, 2022, 2023, 2024, 2025]


def extract_year(year):
    print(f"\n📥 Extraindo {year}...")

    query = {
        "size": BATCH,
        "query": {
            "range": {
                "dataNotificacao": {
                    "gte": f"{year}-01-01",
                    "lte": f"{year}-12-31"
                }
            }
        },
        "sort": ["_doc"]
    }

    r = requests.get(
        BASE_URL + f"?scroll={SCROLL_TIME}",
        auth=(USER, PASS),
        headers={"Content-Type": "application/json"},
        data=json.dumps(query)
    )

    data = r.json()

    if "hits" not in data or "hits" not in data["hits"]:
        print("ERRO:", data)
        return

    scroll_id = data["_scroll_id"]
    hits = data["hits"]["hits"]

    lote = 0
    total = 0

    while True:
        if not hits:
            break

        df = pd.DataFrame([h["_source"] for h in hits])

        output_path = os.path.join(
            OUTPUT,
            f"\batches\datasus_covid_data_pe_{year}_{lote}.csv"
        )

        df.to_csv(output_path, index=False, encoding="utf-8")
        print(f"💾 Lote {lote} salvo ({len(df)} registros)")

        lote += 1
        total += len(df)

        #  próxima página
        r = requests.get(
            SCROLL_URL,
            auth=(USER, PASS),
            headers={"Content-Type": "application/json"},
            data=json.dumps({
                "scroll": SCROLL_TIME,
                "scroll_id": scroll_id
            })
        )

        data = r.json()

        if "hits" not in data or "hits" not in data["hits"]:
            break

        scroll_id = data.get("_scroll_id", scroll_id)
        hits = data["hits"]["hits"]

        time.sleep(0.4)

    print(f"✔ Finalizado {year}: {total} registros")

    requests.delete(
        SCROLL_URL,
        auth=(USER, PASS),
        headers={"Content-Type": "application/json"},
        data=json.dumps({"scroll_id": scroll_id})
    )

def unify_batches_by_year():
    batches_folder = os.path.join(OUTPUT, "batches")
    files = os.listdir(batches_folder)

    for year in YEARS:
        print(f"\n🔎 Processando ano {year}...")

        year_files = [
            f for f in files
            if f.startswith(f"datasus_covid_data_pe_{year}_") and f.endswith(".csv")
        ]

        count = len(year_files)
        print(f"📁 Arquivos encontrados para {year}: {count}")

        if count == 0:
            print(f"⚠️ Nenhum arquivo encontrado para {year}. Pulando...")
            continue

        dataframes = []

        for file in tqdm(year_files, desc=f"Unificando {year}", unit="arquivo"):
            path = os.path.join(batches_folder, file)
            try:
                df = pd.read_csv(path, encoding="utf-8")
                dataframes.append(df)
            except Exception as e:
                print(f"Erro ao ler {file}: {e}")

        final_df = pd.concat(dataframes, ignore_index=True)

        output_path = os.path.join(OUTPUT, f"datasus_covid_data_pe_{year}.csv")
        final_df.to_csv(output_path, index=False, encoding="utf-8")
        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"✅ Ano {year} unificado com sucesso → {output_path}.\n📦 Tamanho final: {file_size_mb:.2f} MB")

if __name__ == "__main__":
    for year in YEARS:
        extract_year(year)
    unify_batches_by_year()