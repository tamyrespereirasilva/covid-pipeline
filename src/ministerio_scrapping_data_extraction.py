import time
import webbrowser
import pyautogui
import zipfile
from pathlib import Path
import os
import pandas as pd
from tqdm import tqdm

# print("Movimente o mouse. Pressione CTRL+C para parar.\n")

# try:
#     while True:
#         x, y = pyautogui.position()
#         print(f"Posição atual → X={x}  Y={y}", end="\r")
#         time.sleep(0.05)

BOTAO_X = 540
BOTAO_Y = 1707

DOWNLOADS = Path(r"C:\Users\janei\Downloads")
DESTINO = Path(r"C:\Users\janei\Downloads\covid-pipeline\data\ministerio_da_saude")
DESTINO.mkdir(parents=True, exist_ok=True)

ZIP_FILENAME = "HIST_PAINEL_COVIDBR_05set2025.zip"
ZIP_PATH = DOWNLOADS / ZIP_FILENAME

def esperar_download(nome_arquivo, timeout=90):
    print(f"Aguardando {nome_arquivo}...")
    for _ in range(timeout):
        if (DOWNLOADS / nome_arquivo).exists():
            print("Arquivo encontrado!")
            return True
        time.sleep(1)
    raise TimeoutError("O download demorou demais.")


def extrair_zip(zip_path, destino):
    print("Extraindo ZIP...")
    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall(destino)
    print("Extração concluída!")


def scrapping():

    print("Abrindo o site...")
    webbrowser.open("https://covid.saude.gov.br/")

    print("Aguardando o navegador abrir...")
    time.sleep(8)

    print("Ativando tela cheia...")
    pyautogui.press("f11")

    time.sleep(4)

    print("Aguardando carregamento da página...")
    time.sleep(10)

    print("Clicando no botão de download...")
    pyautogui.moveTo(BOTAO_X, BOTAO_Y, duration=0.5)
    pyautogui.click()

    time.sleep(3)

    print("Aguardando o arquivo baixar...")
    esperar_download(ZIP_FILENAME)

    print("Saindo da tela cheia...")
    pyautogui.press("f11")

    extrair_zip(ZIP_PATH, DESTINO)

    print("Processo finalizado com sucesso!")


OUTPUT_MINISTERIO = r"C:\Users\janei\Downloads\covid-pipeline\data\ministerio_da_saude"
YEARS = [2020, 2021, 2022, 2023, 2024, 2025]

def unify_ministerio_batches_by_year():
    batches_folder = os.path.join(OUTPUT_MINISTERIO, "batches")
    
    if not os.path.exists(batches_folder):
        print(f"⚠️ A pasta {batches_folder} não existe.")
        return

    files = os.listdir(batches_folder)

    for year in YEARS:
        print(f"\n🔎 Processando ano {year}...")

        year_files = [
            f for f in files
            if f.startswith(f"HIST_PAINEL_COVIDBR_{year}_") and f.endswith(".csv")
        ]

        count = len(year_files)
        print(f"📁 Arquivos encontrados para {year}: {count}")

        if count == 0:
            print(f"⚠️ Nenhum arquivo encontrado para {year}. Pulando...")
            continue

        dataframes = []

        for file in tqdm(sorted(year_files), desc=f"Unificando {year}", unit="arquivo"):
            path = os.path.join(batches_folder, file)
            try:
                # tenta UTF-8
                try:
                    df = pd.read_csv(path, sep=';', encoding='utf-8', on_bad_lines='skip')
                except:
                    # fallback para Latin1
                    df = pd.read_csv(path, sep=';', encoding='latin1', on_bad_lines='skip')
                dataframes.append(df)
            except Exception as e:
                print(f"❌ Erro ao ler {file}: {e}")

        if not dataframes:
            print(f"⚠️ Nenhum dataframe carregado para {year}. Pulando...")
            continue

        final_df = pd.concat(dataframes, ignore_index=True)

        output_path = os.path.join(OUTPUT_MINISTERIO, f"ministerio_covid_data_{year}.csv")
        final_df.to_csv(output_path, index=False, encoding="utf-8", sep=';')

        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"✅ Ano {year} unificado com sucesso → {output_path}")
        print(f"📦 Tamanho final: {file_size_mb:.2f} MB")


if __name__ == "__main__":
    # scrapping()
    unify_ministerio_batches_by_year()
