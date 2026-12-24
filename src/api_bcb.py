import pandas as pd
import time
import requests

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
