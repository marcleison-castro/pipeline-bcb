"""Comunicação com a API do Banco Central (SGS): busca das séries e divisão do período em janelas."""

import pandas as pd
import time
import requests
import logging

def buscar_serie(codigo, data_inicial, data_final):
    """Busca uma série do SGS no período informado e devolve um DataFrame.

    Recebe o código da série e as datas no formato dd/mm/aaaa.
    Devolve as colunas data, valor e codigo_serie, já com os tipos convertidos.
    Se o período não tiver dados, devolve um DataFrame vazio com as mesmas colunas.
    """
    url = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados'
    # Os nomes dataInicial e dataFinal seguem a API; nomes diferentes são ignorados sem aviso
    params = {
        'formato': 'json',
        'dataInicial': data_inicial,
        'dataFinal': data_final
    }
    # Até 5 tentativas para falhas passageiras, com espera que dobra (2, 4, 8, 16 s).
    # Não espera depois da última: se ela falhar, o for termina e cai no RuntimeError do final.
    for tentativa in range(1, 6):
        try:
            # Sem timeout, a requisição pode ficar esperando para sempre
            resposta = requests.get(url, params=params, timeout=30)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as erro:
            logging.warning(f'Série {codigo}, ({data_inicial} a {data_final}) falhou na tentativa:{tentativa}, ERRO:{erro}')
            segundos = 2 ** tentativa
            if tentativa < 5:
                time.sleep(segundos)
            continue

        # Período sem dados (ex.: fim de semana no dólar): a API responde 404 com "Value(s) not found".
        # Não é falha, então não há nova tentativa.
        if resposta.status_code == 404 and 'Value(s) not found' in resposta.text:
            return pd.DataFrame(columns=['data', 'valor', 'codigo_serie'])

        # Erro do servidor ou resposta 200 sem conteúdo: falhas passageiras, mesma reação do except
        if resposta.status_code >= 500 or not resposta.text.strip():
            logging.warning(f'Série {codigo}, ({data_inicial} a {data_final}) falhou na tentativa:{tentativa}, ERRO:{resposta.status_code}')
            segundos = 2 ** tentativa
            if tentativa < 5:
                time.sleep(segundos)
            continue

        # Qualquer outro erro (ex.: 406 por janela acima de 10 anos) é permanente:
        # repetir o mesmo pedido não muda a resposta, então o programa para aqui
        resposta.raise_for_status()

        dados = resposta.json()
        if not dados:
            return pd.DataFrame(columns=['data', 'valor', 'codigo_serie'])
        df = pd.DataFrame(dados)

        # A API devolve data e valor como texto; o formato explícito evita ler 01/12 como 12 de janeiro
        df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
        df['valor'] = pd.to_numeric(df['valor'])
        # A resposta não informa a série; sem esta coluna, as séries ficariam indistinguíveis no banco
        df['codigo_serie'] = codigo
        return df
    raise RuntimeError(f'As tentativas se esgotaram, série:{codigo}, janela:{data_inicial} a {data_final}.')

def gerar_janelas(data_inicial, data_final, anos=10):
    """Divide o período em janelas de no máximo 10 anos e devolve uma lista de tuplas (inicio, fim).

    Existe porque a API limita consultas de séries diárias a 10 anos (erro 406).
    As datas entram e saem como texto no formato dd/mm/aaaa.
    Se o início for depois do fim (série já atualizada), devolve uma lista vazia.
    """
    inicio = pd.to_datetime(data_inicial, format='%d/%m/%Y')
    fim_total = pd.to_datetime(data_final, format='%d/%m/%Y')

    janelas = []

    while inicio <= fim_total:
        # Cada janela termina um dia antes da próxima começar, para nenhum dia vir duplicado.
        # O min() impede a última janela de passar da data final.
        fim_janela = min(inicio + pd.DateOffset(years=anos) - pd.Timedelta(days=1), fim_total)
        janelas.append((
            inicio.strftime('%d/%m/%Y'),
            fim_janela.strftime('%d/%m/%Y'),
        ))
        inicio = fim_janela + pd.Timedelta(days=1)

    return janelas
