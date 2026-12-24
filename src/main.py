"""Execução do pipeline: carga incremental das séries do Banco Central no SQL Server.

Para cada série, busca na API só o que ainda não está no banco e grava janela por janela.
"""

import pandas as pd
from datetime import datetime, timedelta
from api_bcb import buscar_serie, gerar_janelas
from banco import conectar_banco, carregar_fatos, ultima_data
from config import SERIES, DATA_INICIAL
import logging
from pathlib import Path

PASTA_LOG = Path(__file__).parent.parent / 'logs'
PASTA_LOG.mkdir(exist_ok=True) # Cria a pasta; se já existir, não faz nada

logging.basicConfig(
    filename=PASTA_LOG / 'pipeline.log',            # Onde gravar
    level=logging.INFO,                             # grava INFO, WARNING e ERROR   
    format='%(asctime)s %(levelname)s %(message)s', # data e hora, nível, mensagem 
    encoding='utf-8',                               # para os acentos
)

# Calculada a cada execução, por isso fica aqui e não no config
data_final = datetime.today().strftime('%d/%m/%Y')

logging.info('Pipeline iniciado.')
conexao = conectar_banco()

# O finally garante que a conexão feche mesmo se a API falhar no meio da carga
try:
    for codigo in SERIES:
        # Carga incremental: começa no dia seguinte à última data gravada.
        # Série sem dados (primeira execução) começa em DATA_INICIAL.
        ultima = ultima_data(conexao, codigo)
        if ultima is None:
            data_inicio = DATA_INICIAL
        else: 
            data_inicio = (ultima + timedelta(days=1)).strftime('%d/%m/%Y')

        # Se a série já está atualizada, não há janelas e o loop não roda
        for inicio, fim in gerar_janelas(data_inicio, data_final):
            dados = buscar_serie(codigo, inicio, fim)

            # A API pode devolver registros já gravados: em série mensal (IPCA), pedir a partir
            # do dia 2 ainda traz o mês de referência. Mantém só as datas novas.
            if ultima is not None:
                dados = dados[dados['data'] > pd.Timestamp(ultima)]

            if dados.empty:
                logging.info(f'Série: {codigo} | {inicio} a {fim} | sem dados')
                continue

            # Grava a cada janela, com commit próprio. Como as janelas são cronológicas,
            # uma falha no meio deixa gravado um trecho contínuo, e a próxima execução retoma dali.
            total = carregar_fatos(conexao, dados)
            logging.info(f'Série: {codigo} | {inicio} a {fim} | linhas: {total}')
    logging.info('Pipeline finalizado.')
except Exception:
    logging.exception('Falha na execução do código.')
    raise
finally:
    conexao.close()
