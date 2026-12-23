import requests
import pandas as pd
from datetime import datetime, timedelta
import pyodbc
import time

def buscar_serie(codigo, data_inicial, data_final):
    url = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados'
    params = {
        'formato': 'json',
        'dataInicial': data_inicial,
        'dataFinal': data_final
    }
    for tentativa in range(1, 6):
        try:
            resposta = requests.get(url, params=params, timeout=30)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as erro:
            print(f'Série {codigo}, ({data_inicial} a {data_final}) falhou na tentativa:{tentativa}, ERRO:{erro}')
            segundos = 2 ** tentativa
            if tentativa < 5:
                time.sleep(segundos)
            continue

        # Período sem dados (ex.: fim de semana no dólar): a API responde 404
        if resposta.status_code == 404 and 'Value(s) not found' in resposta.text:
            return pd.DataFrame(columns=['data', 'valor', 'codigo_serie'])

        if resposta.status_code >= 500 or not resposta.text.strip():
            print(f'Série {codigo}, ({data_inicial} a {data_final}) falhou na tentativa:{tentativa}, ERRO:{resposta.status_code}')
            segundos = 2 ** tentativa
            if tentativa < 5:
                time.sleep(segundos)
            continue

        resposta.raise_for_status()

        dados = resposta.json()
        if not dados:
            return pd.DataFrame(columns=['data', 'valor', 'codigo_serie'])
        df = pd.DataFrame(dados)

        df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
        df['valor'] = pd.to_numeric(df['valor'])
        df['codigo_serie'] = codigo
        return df
    raise RuntimeError(f'As tentativas se esgotaram, série:{codigo}, janela:{data_inicial} a {data_final}.')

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

def ultima_data(conexao, codigo):
    cursor = conexao.cursor()
    sql = 'SELECT MAX(data) FROM Fato_Indicador WHERE codigo_serie = ?'
    cursor.execute(sql, codigo)
    resultado = cursor.fetchone()[0]
    cursor.close()
    return resultado

# abrir a conexao com o banco
conexao = pyodbc.connect(
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=PipelineBCB;'
    'Trusted_Connection=yes;'
    'TrustServerCertificate=yes;'
)
# data inicial padrão
DATA_INICIAL = '01/01/2010'

# fim = recebe a data atual
data_final = datetime.today().strftime('%d/%m/%Y')

# para cada serie:
series = [1, 432, 433] # dólar venda, Selic meta, IPCA

for codigo in series:
    # consultar no banco a ultima data 
    ultima = ultima_data(conexao, codigo)
    # se a data estiver vazia, o inicio recebe o valor padrão
    if ultima is None:
        data_inicio = DATA_INICIAL
    # senão o inicio = a ultima data registrada + 1
    else: 
        data_inicio = (ultima + timedelta(days=1)).strftime('%d/%m/%Y')
    # gera as janelas
    # para cada janela:
    for inicio, fim in gerar_janelas(data_inicio, data_final):
        # realiza a consulta
        dados = buscar_serie(codigo, inicio, fim)

        # A API pode devolver registros já gravados (ex.: série mensal); mantém só os novos
        if ultima is not None:
            dados = dados[dados['data'] > pd.Timestamp(ultima)]

        if dados.empty:
            print(f'Série: {codigo} | {inicio} a {fim} | sem dados')
            continue
        # insere os dados
        total = carregar_fatos(conexao, dados)
        print(f'Série: {codigo} | {inicio} a {fim} | linhas: {total}')

# encerrar conexão
conexao.close()
