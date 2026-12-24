"""Acesso ao SQL Server: conexão, consulta da última data carregada e gravação dos fatos."""

import pyodbc
from config import STRING_CONEXAO

def conectar_banco():
    """Abre e devolve a conexão com o banco, usando a string definida no config."""
    conexao = pyodbc.connect(STRING_CONEXAO)

    return conexao


def carregar_fatos(conexao, df):
    """Insere as linhas do DataFrame na Fato_Indicador e devolve quantas foram gravadas.

    Recebe a conexão aberta e um DataFrame com as colunas data, valor e codigo_serie.
    A chave primária (codigo_serie, data) faz o banco recusar qualquer dia já gravado.
    """
    cursor = conexao.cursor()
    # Envia as linhas em lote, em vez de uma requisição por linha
    cursor.fast_executemany = True

    # data_carga fica de fora: o DEFAULT SYSDATETIME() da tabela preenche
    sql = 'INSERT INTO Fato_Indicador (data, codigo_serie, valor) VALUES (?, ?, ?)'

    # O pyodbc não aceita Timestamp nem numpy.int64, então cada valor vira um tipo Python puro
    linhas = [
        (linha.data.date(), int(linha.codigo_serie), float(linha.valor))
        for linha in df.itertuples(index=False)
    ]

    cursor.executemany(sql, linhas)
    # Sem o commit, o SQL Server desfaz a inserção quando a conexão fecha
    conexao.commit()
    cursor.close()

    return len(linhas)

def ultima_data(conexao, codigo):
    """Devolve a última data gravada da série, ou None se a série ainda não tem dados."""
    cursor = conexao.cursor()
    # O código vai como parâmetro (?), nunca montado no texto do SQL, para evitar SQL injection
    sql = 'SELECT MAX(data) FROM Fato_Indicador WHERE codigo_serie = ?'
    cursor.execute(sql, codigo)
    resultado = cursor.fetchone()[0]
    cursor.close()
    return resultado
