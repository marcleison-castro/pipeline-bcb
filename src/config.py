"""Configurações do pipeline: tudo o que se ajusta sem mexer na lógica."""

# Início do histórico na primeira carga de uma série (quando ela ainda não tem nenhum dado no banco)
DATA_INICIAL = '01/01/2010'

# Códigos das séries no SGS do Banco Central: dólar venda (1), Selic meta (432) e IPCA mensal (433).
# Cada código precisa existir antes na tabela Dim_Serie, por causa da chave estrangeira da Fato_Indicador.
SERIES = [1, 432, 433]

# Conexão com o SQL Server local, pela autenticação do Windows (sem senha no código).
# TrustServerCertificate é necessário porque o ODBC Driver 18 exige criptografia,
# e o SQL Server local usa um certificado que o Windows não reconhece.
STRING_CONEXAO = (
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=PipelineBCB;'
    'Trusted_Connection=yes;'
    'TrustServerCertificate=yes;'
)
