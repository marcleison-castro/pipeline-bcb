import pandas as pd
from datetime import datetime, timedelta
from api_bcb import buscar_serie, gerar_janelas
from banco import conectar_banco, carregar_fatos, ultima_data
from config import SERIES, DATA_INICIAL

# fim = recebe a data atual
data_final = datetime.today().strftime('%d/%m/%Y')

conexao = conectar_banco()

try:
    for codigo in SERIES:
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
finally:
    # Encerrar conexão com o banco
    conexao.close()