# # Executa scripts de extração antes do processamento
# runpy.run_path(r"C:\Users\janei\Downloads\covid-pipeline\src\datasus_api_data_extraction.py")
# runpy.run_path(r"C:\Users\janei\Downloads\covid-pipeline\src\ministerio_scrapping_data_extraction.py")


import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, when, to_date, lit, year, month, concat, lpad
)
from pyspark.sql.types import IntegerType, StringType

spark = SparkSession.builder.appName("covid_pipeline").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

BASE_DATA = "/opt/spark-data/data"
BASE_OUT = "/opt/spark-data/processed"

def add_mes_ano(df, col_data):
    return df.withColumn(
        "mesAno",
        concat(lpad(month(col(col_data)).cast("string"), 2, "0"),
               lit("-"),
               year(col(col_data)).cast("string"))
    )


def process_datasus(df):

    expected_cols = [
        "idade", "sexo", "racaCor", "condicoes",
        "estadoNotificacao", "municipioNotificacao",
        "dataNotificacao", "dataInicioSintomas", "evolucaoCaso",
        "dataEncerramento", "classificacaoFinal",
        "codigoRecebeuVacina", "dataPrimeiraDose", "dataSegundaDose"
    ]

    # filtrar somente colunas que existem no CSV
    df = df.select([c for c in expected_cols if c in df.columns])

    # Filtros territoriais (RMR)
    municipios_rmr = [
        "Abreu e Lima","Araçoiaba","Cabo de Santo Agostinho","Camaragibe",
        "Igarassu","Ilha de Itamaracá","Ipojuca","Itapissuma",
        "Jaboatão dos Guararapes","Moreno","Olinda","Paulista",
        "Recife","São Lourenço da Mata"
    ]

    df = df.filter(col("estadoNotificacao") == "Pernambuco")
    df = df.filter(col("municipioNotificacao").isin(municipios_rmr))

    # Convertendo tipos
    for s in ["sexo","racaCor","condicoes","estadoNotificacao",
              "municipioNotificacao","evolucaoCaso","classificacaoFinal"]:
        df = df.withColumn(s, col(s).cast(StringType()))

    for i in ["idade", "codigoRecebeuVacina"]:
        df = df.withColumn(i, col(i).cast(IntegerType()))

    for d in ["dataNotificacao", "dataInicioSintomas", "dataEncerramento",
              "dataPrimeiraDose", "dataSegundaDose"]:
        df = df.withColumn(d, to_date(col(d), "yyyy-MM-dd"))

    # Flags
    df = df.withColumn("flNotificado",
                       when(col("dataNotificacao").isNotNull(), 1).otherwise(0))

    df = df.withColumn("flConfirmacao",
                       when(col("classificacaoFinal").contains("Confirma"),
                            1).otherwise(0))

    df = df.withColumn("flNotificacaoConfirmada",
                       when((col("flNotificado") == 1) & (col("flConfirmacao") == 1), 1).otherwise(0))

    df = df.withColumn("flObitoCovid",
                       when((col("flConfirmacao") == 1) & (col("evolucaoCaso") == "Óbito"), 1).otherwise(0))

    df = df.withColumn("flVacinado",
                       when((col("dataPrimeiraDose").isNotNull()) |
                            (col("dataSegundaDose").isNotNull()), 1).otherwise(0))

    # MUNICÍPIO AJUSTADO
    df = df.withColumn("municipio", col("municipioNotificacao"))

    # --------------------------  
    #  NOTIFICAÇÕES POR MÊS/ANO  
    # --------------------------
    notif = df.filter(col("flNotificacaoConfirmada") == 1)
    notif = add_mes_ano(notif, "dataNotificacao")

    notif = (
        notif.groupBy("municipio", "mesAno")
        .count()
        .withColumnRenamed("count", "notificacoes")
    )

    # --------------------------  
    #  VACINAÇÕES POR MÊS/ANO  
    # --------------------------
    vac = df.filter(col("flVacinado") == 1)
    vac = add_mes_ano(vac, "dataPrimeiraDose")

    vac = (
        vac.groupBy("municipio", "mesAno")
        .count()
        .withColumnRenamed("count", "numero_vacinados")
    )

    return notif, vac


def process_ministerio(df):

    df = df.select("estado", "municipio", "data", "casosNovos", "obitosNovos")

    municipios_rmr = [
        "Abreu e Lima","Araçoiaba","Cabo de Santo Agostinho","Camaragibe",
        "Igarassu","Ilha de Itamaracá","Ipojuca","Itapissuma",
        "Jaboatão dos Guararapes","Moreno","Olinda","Paulista",
        "Recife","São Lourenço da Mata"
    ]

    df = df.filter(col("estado") == "PE")
    df = df.filter(col("municipio").isin(municipios_rmr))

    df = df.withColumn("data", to_date(col("data"), "yyyy-MM-dd"))
    df = df.withColumn("casosNovos", col("casosNovos").cast(IntegerType()))
    df = df.withColumn("obitosNovos", col("obitosNovos").cast(IntegerType()))

    df = add_mes_ano(df, "data")

    df = (
        df.groupBy("municipio", "mesAno")
        .agg({"casosNovos": "sum"})
        .withColumnRenamed("sum(casosNovos)", "notificacoes")
    )

    return df

# -----------------------------------------------------
# 🔧 Função geral para processar pastas
# -----------------------------------------------------
def process_folder(folder_name, processor, target_folder):

    path = os.path.join(BASE_DATA, folder_name)
    out_path = os.path.join(BASE_OUT, target_folder)
    os.makedirs(out_path, exist_ok=True)

    for file in os.listdir(path):
        if not file.lower().endswith(".csv"):
            continue

        print(f"➡ Lendo arquivo: {path}/{file}")

        df = spark.read.csv(f"{path}/{file}", header=True, sep=";", encoding="utf-8")

        if folder_name == "datasus":
            notif, vac = processor(df)

            # salvar duas tabelas
            notif.write.mode("overwrite").option("header", True).csv(f"{out_path}/{file}_notificacoes.csv")
            vac.write.mode("overwrite").option("header", True).csv(f"{out_path}/{file}_vacinacoes.csv")

        else:
            result = processor(df)
            result.write.mode("overwrite").option("header", True).csv(f"{out_path}/{file}_notificacoes.csv")

# -----------------------------------------------------
# 🚀 EXECUÇÃO
# -----------------------------------------------------
process_folder("datasus", process_datasus, "datasus")
process_folder("ministerio", process_ministerio, "ministerio")

print("✔ PROCESSAMENTO FINALIZADO COM SUCESSO!")




