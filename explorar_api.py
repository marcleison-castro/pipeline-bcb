import requests
import pandas as pd
from datetime import datetime
import pyodbc

def buscar_serie(codigo, data_inicial, data_final):
    url = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados'
    params = {
        'formato': 'json',
        'dataInicial': data_inicial,
        'dataFinal': data_final
    }

    resposta = requests.get(url, params=params, timeout=30)
    resposta.raise_for_status()
    if not resposta.text.strip():
        raise ValueError(f'Série {codigo} ({data_inicial} a {data_final}): resposta vazia')
    df = pd.DataFrame(resposta.json())
    df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
    df['valor'] = pd.to_numeric(df['valor'])
    df['codigo_serie'] = codigo
    return df

def gerar_janelas(data_inicial, data_final, anos=10):
    inicio = pd.to_datetime(data_inicial, format='%d/%m/%Y')
    fim_total = pd.to_datetime(data_final, format='%d/%m/%Y')

    janelas = []

    while inicio <= fim_total:
        fim_janela = min(inicio + pd.DateOffset(years=anos) - pd.Timedelta(days=1), fim_total)
        janelas.append((
            inicio.strftime('%d/%m/%Y'),
            fim_janela.strftime('%d/%m/%Y'),
        ))
        inicio = fim_janela + pd.Timedelta(days=1)

    return janelas

def carregar_fatos(conexao, df):
    cursor = conexao.cursor()
    cursor.fast_executemany = True

    sql = 'INSERT INTO Fato_Indicador (data, codigo_serie, valor) VALUES (?, ?, ?)'

    linhas = [
        (linha.data.date(), int(linha.codigo_serie), float(linha.valor))
        for linha in df.itertuples(index=False)
    ]

    cursor.executemany(sql, linhas)
    conexao.commit()
    cursor.close()

    return len(linhas)


series = {1: 'dolar_venda', 432: 'selic_meta', 433: 'ipca_mensal'}
data_inicial = '01/01/2010'
data_final = '18/12/2026'

lista_dfs = []

for codigo in series:
    for inicio, fim in gerar_janelas(data_inicial, data_final) :
        dados = buscar_serie(codigo, inicio, fim)
        lista_dfs.append(dados)

df_final = pd.concat(lista_dfs, ignore_index=True)  

conexao = pyodbc.connect(
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=PipelineBCB;'
    'Trusted_Connection=yes;'
    'TrustServerCertificate=yes;'
)
total = carregar_fatos(conexao, df_final)
print(f'{total} linhas carregadas')
conexao.close()

df_final.to_csv('dados/bruto.csv', index=False)
df_final = pd.read_csv('dados/bruto.csv', parse_dates=['data'])