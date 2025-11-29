import pandas as pd
import plotly.express as px
import os


DATASUS_PATH = r"C:\Users\janei\Downloads\covid-pipeline\data\datasus"
MINISTERIO_PATH = r"C:\Users\janei\Downloads\covid-pipeline\data\ministerio_da_saude"

municipios = [
    "Abreu e Lima", "Araçoiaba", "Cabo de Santo Agostinho", "Camaragibe",
    "Igarassu", "Ilha de Itamaracá", "Ipojuca", "Itapissuma",
    "Jaboatão dos Guararapes", "Moreno", "Olinda", "Paulista",
    "Recife", "São Lourenço da Mata"
]


@st.cache_data
def load_all_data(path, municipio_col, year_col=None):
    all_files = [os.path.join(path, f) for f in os.listdir(path) if f.endswith('.csv')]
    dfs = []
    for file in all_files:
        df = pd.read_csv(file, encoding="utf-8", delimiter=";")
        df = df[df[municipio_col].isin(municipios)]
        dfs.append(df)
    full_df = pd.concat(dfs, ignore_index=True)
    return full_df


st.sidebar.title("Seleção de Cidade")
cidade_selecionada = st.sidebar.selectbox("Escolha a cidade:", municipios)

# MINISTERIO
df_ministerio = load_all_data(MINISTERIO_PATH, "municipio")
df_ministerio = df_ministerio[['estado', 'municipio', 'data', 'casosNovos', 'obitosNovos']]
df_ministerio = df_ministerio[df_ministerio["estado"] == "PE"].copy()
df_ministerio['data'] = pd.to_datetime(df_ministerio['data'], errors='coerce')
df_ministerio['mesAno'] = df_ministerio['data'].dt.strftime('%m-%Y')
df_ministerio = df_ministerio.groupby(['municipio','mesAno'], as_index=False).agg(notificacoes=('casosNovos','sum'))

# DATASUS
df_datasus = load_all_data(DATASUS_PATH, "municipioNotificacao")
df_datasus['dataNotificacao'] = pd.to_datetime(df_datasus['dataNotificacao'], errors='coerce')
df_datasus['dataPrimeiraDose'] = pd.to_datetime(df_datasus['dataPrimeiraDose'], errors='coerce')
df_datasus['flNotificado'] = df_datasus['dataNotificacao'].notna().astype(int)
df_datasus['flConfirmacao'] = df_datasus['classificacaoFinal'].apply(
    lambda x: 1 if pd.notna(x) and ('Confirmado' in x or 'Confirmação' in x) else 0
)
df_datasus['flNotificacaoConfirmada'] = ((df_datasus['flNotificado']==1) & (df_datasus['flConfirmacao']==1)).astype(int)
df_datasus['flVacinado'] = ((df_datasus['dataPrimeiraDose'].notna()) | (df_datasus['dataSegundaDose'].notna())).astype(int)

# Notificações
df_notificacoes = df_datasus[df_datasus['flNotificacaoConfirmada']==1].copy()
df_notificacoes['mesAno'] = df_notificacoes['dataNotificacao'].dt.to_period('M').astype(str)
df_notificacoes = df_notificacoes.groupby(['municipio','mesAno'], as_index=False).agg(notificacoes=('flNotificacaoConfirmada','sum'))

# Vacinados
df_vacinados = df_datasus[df_datasus['flVacinado']==1].copy()
df_vacinados['mesAno'] = df_vacinados['dataPrimeiraDose'].dt.to_period('M').astype(str)
df_vacinados = df_vacinados.groupby(['municipio','mesAno'], as_index=False).agg(numero_vacinados=('flVacinado','sum'))


df_ministerio_cidade = df_ministerio[df_ministerio['municipio']==cidade_selecionada]
df_notificacoes_cidade = df_notificacoes[df_notificacoes['municipio']==cidade_selecionada]
df_vacinados_cidade = df_vacinados[df_vacinados['municipio']==cidade_selecionada]


st.title(f"COVID-19 - {cidade_selecionada}")

st.subheader("Ministério da Saúde - Notificações")
fig1 = px.bar(df_ministerio_cidade, x='mesAno', y='notificacoes', barmode='group',
              labels={'mesAno':'Mês-Ano','notificacoes':'Número'})
st.plotly_chart(fig1, use_container_width=True)

st.subheader("DATASUS - Notificações Confirmadas")
fig2 = px.bar(df_notificacoes_cidade, x='mesAno', y='notificacoes', barmode='group',
              labels={'mesAno':'Mês-Ano','notificacoes':'Número'})
st.plotly_chart(fig2, use_container_width=True)

st.subheader("DATASUS - Vacinados")
fig3 = px.bar(df_vacinados_cidade, x='mesAno', y='numero_vacinados', barmode='group',
              labels={'mesAno':'Mês-Ano','numero_vacinados':'Número'},
              color_discrete_sequence=['green'])
st.plotly_chart(fig3, use_container_width=True)
