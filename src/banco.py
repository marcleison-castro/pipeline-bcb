import pyodbc

def conectar_banco():
    conexao = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=localhost;'
        'DATABASE=PipelineBCB;'
        'Trusted_Connection=yes;'
        'TrustServerCertificate=yes;'
    )

    return conexao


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
