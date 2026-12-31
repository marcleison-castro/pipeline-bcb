# Pipeline de Indicadores Econômicos do Banco Central

Pipeline de dados que coleta diariamente câmbio, juros e inflação da API do Banco Central, grava os dados de forma incremental no SQL Server e alimenta um painel no Power BI.

> **Pergunta de negócio:** como câmbio, juros e inflação afetam o custo de uma importadora?

![Painel do projeto](docs/painel.png)

**[Abrir o painel interativo](https://app.powerbi.com/view?r=eyJrIjoiMWY4YzgyMzctZDVhMS00ZDgwLWJhNjItZTZiYjQzYzdhYjQ3IiwidCI6ImMwOGZkMzZlLTJmMTMtNDQyMS1hZmQ0LTk1MzFlNTRkZDllNCJ9)** (versão publicada, com os dados até nov/2026; veja as [limitações](#limitações))

---

## O que o projeto faz

1. **Extrai** três séries do SGS (Sistema Gerenciador de Séries Temporais) do Banco Central, desde 01/01/2010.
2. **Carrega** no SQL Server apenas os dados que ainda não estão no banco (carga incremental).
3. **Roda sozinho** todos os dias pelo Agendador de Tarefas do Windows, com registro de cada execução em arquivo de log.
4. **Organiza** os dados por mês numa view analítica, com indicadores derivados (IPCA acumulado em 12 meses e juro real).
5. **Apresenta** os indicadores num painel de uma página no Power BI.

| Código SGS | Série | Periodicidade | Unidade |
|---|---|---|---|
| 1 | Dólar comercial (venda) | Diária (dias úteis) | R$/US$ |
| 432 | Selic meta (Copom) | Diária | % a.a. |
| 433 | IPCA | Mensal | % a.m. |

## Arquitetura

```
API do Banco Central (SGS)
        │  requests, janelas de até 10 anos, até 5 tentativas
        ▼
Python (src/)
        │  pandas: conversão de tipos e filtro de registros já gravados
        │  pyodbc: inserção em lote, com commit por janela
        ▼
SQL Server (PipelineBCB)
        │  Fato_Indicador + Dim_Serie
        │  vw_Indicadores_Mensal
        ▼
Power BI (powerbi/Indicadores_Economicos.pbip)
```

## Decisões técnicas

**Janelas de 10 anos.** A API recusa consultas de séries diárias com mais de 10 anos (erro 406). O pipeline divide o período em janelas consecutivas, cada uma terminando um dia antes da próxima, para não duplicar datas.

**Carga incremental.** Para cada série, o pipeline consulta a última data gravada e busca só a partir do dia seguinte. Se a série estiver vazia, começa em 01/01/2010. Se o computador ficar desligado alguns dias, a próxima execução busca tudo o que faltou.

**Proteção contra duplicados.** A chave primária `(codigo_serie, data)` impede que o mesmo dia seja gravado duas vezes. Além disso, o Python descarta registros iguais ou anteriores à última data gravada, porque, em séries mensais, a API devolve o mês de referência mesmo quando a consulta começa depois do dia 1.

**Commit por janela.** Cada janela é gravada com o seu próprio commit. Como as janelas são processadas em ordem cronológica, uma falha no meio deixa gravado um trecho contínuo, e a execução seguinte retoma de onde parou.

**Falhas passageiras e permanentes.** São tratadas de forma diferente:

| Situação | Tratamento |
|---|---|
| Timeout, falha de conexão, erro 5xx ou resposta vazia | Até 5 tentativas, com espera de 2, 4, 8 e 16 segundos |
| Período sem dados (404 com "Value(s) not found", ex.: fim de semana) | Tratado como "sem dados", sem nova tentativa |
| Outros erros (ex.: 406) | A execução para na hora, porque repetir o pedido não muda a resposta |

**Log.** Cada execução registra em `logs/pipeline.log` o início, as linhas carregadas por série e janela, os avisos de novas tentativas, o fim, e os erros com o traceback completo. Quando ocorre um erro, o programa termina com código de erro, para que o Agendador de Tarefas mostre a execução como falha.

**Configuração separada.** As séries, a data inicial do histórico e a conexão com o banco ficam em `src/config.py`. A conexão usa a autenticação do Windows, sem senha no código.

## Modelo de dados

![Modelo dimensional: fato, dimensão, relacionamento e grão de cada camada](docs/modelo_de_dados.png)

- **`Dim_Serie`**: cadastro das séries (código, nome, periodicidade e unidade).
- **`Fato_Indicador`**: um valor por série por data, com a data da carga preenchida pelo banco.
- **`vw_Indicadores_Mensal`**: uma linha por mês, pronta para o Power BI.

| Coluna da view | Cálculo |
|---|---|
| `dolar_medio` | Média do dólar no mês (mostra a tendência) |
| `dolar_fechamento` | Dólar do último dia útil do mês (referência pontual) |
| `selic_meta` | Meta Selic em vigor no fim do mês |
| `ipca_mensal` | IPCA do mês |
| `ipca_12m` | IPCA acumulado em 12 meses, composto (vazio nos 11 primeiros meses da série) |
| `juro_real` | Juro real exato: (1 + Selic) ÷ (1 + IPCA 12 meses) − 1 |
| `mes_fechado` | 1 para meses encerrados e 0 para o mês em andamento |

O mês em andamento aparece com a média parcial do dólar e, até a divulgação do IPCA, com o IPCA e o juro real vazios. A coluna `mes_fechado` permite que o painel trate esse mês à parte.

## O painel

Uma página, com:

- **custo de uma fatura de US$ 100 mil**, em reais, pelo dólar de fechamento do último mês fechado: o valor, a diferença em reais contra o mesmo mês do ano anterior e a **variação real**, descontado o IPCA em 12 meses: (1 + variação do dólar) ÷ (1 + IPCA 12 meses) − 1;
- **cartões** do último mês fechado: dólar de fechamento, Selic meta, IPCA em 12 meses e juro real, cada um com a variação em relação ao mesmo mês do ano anterior;
- **gráfico de linha do dólar médio**, com o histórico completo;
- **gráfico de linha da Selic e do IPCA em 12 meses**, na mesma escala, em que a distância entre as linhas é o juro real;
- **filtro de intervalo de datas** para os gráficos.

Os cartões usam o dólar de **fechamento**, e o gráfico usa a **média** do mês. A escolha muda a leitura: em nov/2026, a variação real da fatura é de −0,73% pelo fechamento (o dólar subiu menos que a inflação) e de +1,18% pela média. O painel deixa explícito qual dólar cada visual usa.

As medidas DAX ficam numa tabela própria (`_Medidas`).

O painel foi construído com apoio do Claude Code, a partir de uma especificação que eu escrevi: a pergunta de negócio, os indicadores e as regras de cada cartão. Cada número foi conferido contra a view no SQL Server. Foi nessa revisão que as variações dos cartões passaram a usar cores neutras, porque o verde para a alta do dólar sugeria algo bom para uma importadora.

## Como reproduzir

### Pré-requisitos

- Windows
- Python 3.11 ou superior
- SQL Server (local)
- ODBC Driver 18 for SQL Server
- Power BI Desktop

### Passos

1. Clone o repositório e crie o ambiente virtual:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. No SQL Server, rode os scripts da pasta `sql`, em ordem:
   - `01_criar_banco_e_tabelas.sql`: cria o banco, as tabelas e cadastra as séries;
   - `02_view_indicadores_mensal.sql`: cria a view.
3. Se o seu servidor não for `localhost`, ajuste a conexão em `src/config.py`.
4. Rode a primeira carga (busca o histórico desde 2010):
   ```
   python src/main.py
   ```
5. Abra `powerbi/Indicadores_Economicos.pbip` no Power BI Desktop e atualize os dados.

### Agendamento diário

No Agendador de Tarefas do Windows, use **Criar Tarefa** com:

| Aba | Configuração |
|---|---|
| Geral | Executar somente quando o usuário estiver conectado (a conexão com o banco usa o usuário do Windows) |
| Disparadores | Diariamente, às 19:00 |
| Ações, Programa/script | `<pasta do projeto>\.venv\Scripts\python.exe` |
| Ações, Argumentos | `src\main.py` |
| Ações, Iniciar em | `<pasta do projeto>` |
| Configurações | Executar a tarefa assim que possível após uma inicialização agendada ser perdida; interromper se executar por mais de 1 hora |

O programa é o `python.exe` do ambiente virtual porque é ele que tem as bibliotecas instaladas. O log é gravado a partir da localização do próprio código, e por isso funciona mesmo quando o Agendador inicia o processo em outra pasta.

## Estrutura do projeto

```
pipeline-bcb/
├── src/
│   ├── config.py      # séries, data inicial e conexão
│   ├── api_bcb.py     # busca na API e divisão em janelas
│   ├── banco.py       # conexão, última data gravada e carga
│   └── main.py        # orquestra a execução e configura o log
├── sql/
│   ├── 01_criar_banco_e_tabelas.sql
│   └── 02_view_indicadores_mensal.sql
├── powerbi/           # relatório em formato PBIP e tema
├── logs/              # gerado na execução (fora do Git)
└── requirements.txt
```

## Limitações

- **Revisões de valores antigos.** A carga incremental busca apenas datas novas. Se o Banco Central corrigir um valor já gravado, o pipeline não percebe.
- **Séries novas.** Para incluir uma série, o código precisa ser cadastrado antes na `Dim_Serie`, por causa da chave estrangeira, e acrescentado em `src/config.py`.
- **Relatório publicado.** O SQL Server é local e não há gateway. Por isso, um relatório publicado mostra os dados do dia da publicação. O banco continua sendo atualizado todos os dias pelo pipeline.
- **Custo da fatura simplificado.** O cartão mostra só o efeito do câmbio: não inclui impostos, frete nem juros do financiamento, porque o custo real do crédito depende do spread que cada empresa paga ao banco. A variação real usa o IPCA, que mede preços ao consumidor, não necessariamente os preços praticados pela importadora.
- **Execução local.** O agendamento depende de o computador estar ligado e com o usuário conectado. Execuções perdidas são recuperadas na execução seguinte.

## Tecnologias

Python (requests, pandas, pyodbc, logging) · SQL Server (T-SQL, CTEs, funções de janela) · Power BI (DAX, PBIP) · Claude Code · Git · Agendador de Tarefas do Windows

## Autor

**Marcleison Castro**

- Portfólio: [marcleison-castro.github.io](https://marcleison-castro.github.io)
- LinkedIn: [linkedin.com/in/marcleison-castro-a997bb364](https://www.linkedin.com/in/marcleison-castro-a997bb364)
