"""Execução do pipeline: carga incremental das séries do Banco Central no SQL Server.

Para cada série, busca na API só o que ainda não está no banco e grava janela por janela.
"""

import pandas as pd
from datetime import datetime, timedelta
from api_bcb import buscar_serie, gerar_janelas
from banco import conectar_banco, carregar_fatos, ultima_data
from config import SERIES, DATA_INICIAL

# Calculada a cada execução, por isso fica aqui e não no config
data_final = datetime.today().strftime('%d/%m/%Y')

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
                print(f'Série: {codigo} | {inicio} a {fim} | sem dados')
                continue

            # Grava a cada janela, com commit próprio. Como as janelas são cronológicas,
            # uma falha no meio deixa gravado um trecho contínuo, e a próxima execução retoma dali.
            total = carregar_fatos(conexao, dados)
            print(f'Série: {codigo} | {inicio} a {fim} | linhas: {total}')
finally:
    conexao.close()
