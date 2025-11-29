# COVID-19 ETL Pipeline – DATASUS & Ministério da Saúde

Pipeline completo de **Extração, Transformação e Visualização** de dados de COVID-19, utilizando:

✅ *Python (requests, pandas, pyautogui)*
✅ *PySpark para processamento distribuído*
✅ *Docker para orquestração e ambiente reprodutível*
✅ *Streamlit para geração de dashboards interativos*
✅ *Dados oficiais do DATASUS e Ministério da Saúde*

---

## **📌 Visão Geral do Projeto**

Este projeto implementa um pipeline ETL completo para analisar casos de COVID-19 na **Região Metropolitana do Recife (RMR)** utilizando duas bases governamentais:

### **1. DATASUS – API e-SUS Notifica**

* Extração via API (`Elasticsearch`)
* Paginação com Scroll API
* Salvamento em lotes de 10.000 registros
* Unificação anual dos lotes
* Foco no estado de Pernambuco

### **2. Ministério da Saúde – Painel COVID**

* Automação de download usando *pyautogui* + navegador
* Extração do ZIP
* Padronização e unificação dos arquivos anuais

### **3. Processamento com PySpark**

* Filtragem da RMR
* Conversão de tipos
* Geração de flags:

  * Notificado
  * Confirmação
  * Notificação confirmada
  * Óbito por COVID-19
  * Vacinado
* Agregações por **município x mês/ano**

### **4. Dashboard em Streamlit**

* Navegação por cidade
* Análises mensais:

  * Notificações (DATASUS + Ministério)
  * Vacinados (DATASUS)
* Gráficos interativos com Plotly

---

## **📁 Estrutura do Projeto**

```
covid-pipeline/
│
├── docker-compose.yml
├── Dockerfile-spark
│
├── data/
│   ├── datasus/
│   └── ministerio_da_saude/
│
├── processed/               # Saídas do PySpark
│
├── src/
│   ├── datasus_api_data_extraction.py
│   ├── ministerio_scrapping_data_extraction.py
│   ├── main.py              # Pipeline ETL PySpark
│   └── utils/
│
└── app.py                   # Dashboard Streamlit
```

---

## **🚀 Execução do Pipeline**

A execução do projeto é dividida em quatro etapas:

---

# **1️⃣ Extração – DATASUS (API)**

Arquivo: `datasus_api_data_extraction.py`

### Funcionalidades:

* Conecta à API (`/desc-esus-notifica-estado-pe/_search`)
* Faz scroll até extrair 100% do ano solicitado
* Salva lotes em `data/datasus/batches/`
* Unifica por ano em:
  `data/datasus/datasus_covid_data_pe_YYYY.csv`

### Comando:

```bash
python src/datasus_api_data_extraction.py
```

---

# **2️⃣ Extração – Ministério da Saúde (Scraping com PyAutoGUI)**

Arquivo: `ministerio_scrapping_data_extraction.py`

### Funcionalidades:

* Abre o painel: [https://covid.saude.gov.br/](https://covid.saude.gov.br/)
* Entra em tela cheia
* Clica no botão de download usando coordenadas X/Y
* Aguarda o download do ZIP
* Extrai arquivos CSV
* Unifica anualmente

### Comando:

```bash
python src/ministerio_scrapping_data_extraction.py
```

⚠️ **Interação manual não é necessária**, mas a tela deve estar ativa para clique do PyAutoGUI.

---

# **3️⃣ Processamento – PySpark**

Arquivo: `main.py`

### Funcionalidades principais:

### **✔ Padronização das datas**

* `dataNotificacao`
* `dataInicioSintomas`
* `dataPrimeiraDose`
* `dataSegundaDose`

### **✔ Criação das flags**

| Coluna                    | Descrição                  |
| ------------------------- | -------------------------- |
| `flNotificado`            | Possui data de notificação |
| `flConfirmacao`           | Texto contém “Confirmado”  |
| `flNotificacaoConfirmada` | Notificado + Confirmado    |
| `flObitoCovid`            | Confirmado + Óbito         |
| `flVacinado`              | Tomou 1ª ou 2ª dose        |

### **✔ Agregações**

* Notificações por mês/ano
* Vacinados por mês/ano
* Casos novos do Ministério

### **✔ Saída organizada**

```
processed/
├── datasus/
│   ├── ..._notificacoes.csv
│   └── ..._vacinacoes.csv
└── ministerio/
    └── ..._notificacoes.csv
```

### Comando:

```bash
docker compose up --build
```

---

# **4️⃣ Visualização – Streamlit**

Arquivo: `app.py`

### O dashboard permite:

* Selecionar qualquer município da RMR
* Visualizar:

  * **Notificações (ministério)**
  * **Notificações confirmadas (DATASUS)**
  * **Vacinados (DATASUS)**

### Rodar:

```bash
streamlit run app.py
```

---

## **🧱 Docker**

O projeto possui:

* Imagem para Spark
* Volume persistente
* Mapeamento de pastas `data/` e `processed/`
* Execução automática do `main.py`

### Subir o ambiente completo:

```bash
docker compose up --build
```

---

## **🛠 Tecnologias Utilizadas**

| Tecnologia    | Uso                             |
| ------------- | ------------------------------- |
| **Python**    | Extração e unificação dos dados |
| **PySpark**   | Processamento distribuído       |
| **Docker**    | Ambiente reprodutível           |
| **Streamlit** | Interface visual                |
| **Plotly**    | Gráficos interativos            |
| **PyAutoGUI** | Automação do download           |
| **TQDM**      | Barras de progresso             |
| **Pandas**    | Manipulação de dados            |

---

## **🌎 Municípios analisados (RMR)**

* Abreu e Lima
* Araçoiaba
* Cabo de Santo Agostinho
* Camaragibe
* Igarassu
* Ilha de Itamaracá
* Ipojuca
* Itapissuma
* Jaboatão dos Guararapes
* Moreno
* Olinda
* Paulista
* Recife
* São Lourenço da Mata

---

## **📚 Objetivo Final**

Criar uma plataforma completa capaz de:

✔ Baixar dados brutos
✔ Limpar, padronizar e transformar
✔ Processar com PySpark
✔ Armazenar no Docker
✔ Exibir dashboards e insights sobre COVID-19

O sistema é totalmente modular e pode ser estendido para outras regiões, indicadores e bases governamentais.

---

## **📄 Licença**

Este projeto é de uso livre para fins acadêmicos, científicos e governamentais.
