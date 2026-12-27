CREATE OR ALTER VIEW vw_Indicadores_Mensal AS
WITH dolar_base AS (
SELECT
	DATEFROMPARTS(YEAR(data), MONTH(data), 1) as mes,
	valor,
	data,
	ROW_NUMBER() OVER(PARTITION BY DATEFROMPARTS(YEAR(data), MONTH(data), 1) ORDER BY data DESC) as rn
FROM 
	Fato_Indicador
WHERE codigo_serie = 1
),
dolar_mensal AS (
SELECT
	mes,
	AVG(valor) as dolar_medio,
	MAX(CASE WHEN rn = 1 THEN valor END) as dolar_fechamento
FROM dolar_base
GROUP BY mes
),
selic_base AS (
SELECT
	DATEFROMPARTS(YEAR(data), MONTH(data), 1) as mes,
	valor,
	data,
	ROW_NUMBER() OVER(PARTITION BY DATEFROMPARTS(YEAR(data), MONTH(data), 1) ORDER BY data DESC) as rn
FROM 
	Fato_Indicador
WHERE codigo_serie = 432
),
selic_mensal AS (
SELECT
	mes,
	MAX(CASE WHEN rn = 1 THEN valor END) as selic_meta
FROM selic_base
GROUP BY mes
),
ipca_mensal AS (
SELECT
	DATEFROMPARTS(YEAR(data), MONTH(data), 1) AS mes,
	valor as ipca_mensal,
	CASE
		WHEN COUNT(*) OVER (ORDER BY data ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) = 12
		THEN (EXP(SUM(LOG(1 + valor / 100)) OVER (ORDER BY data ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)) - 1) * 100 
	END AS ipca_12m
FROM 
	Fato_Indicador
WHERE codigo_serie = 433
)
SELECT
	dm.mes, 
	dm.dolar_medio, 
	dm.dolar_fechamento, 
	sm.selic_meta, 
	im.ipca_mensal,
	im.ipca_12m,
	((1 + sm.selic_meta / 100) / (1 + im.ipca_12m / 100) - 1) * 100 AS juro_real,
	(CASE WHEN dm.mes < DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1)  THEN 1 ELSE 0 END) AS mes_fechado
FROM 
	dolar_mensal dm
LEFT JOIN selic_mensal sm ON dm.mes = sm.mes
LEFT JOIN ipca_mensal im ON dm.mes = im.mes