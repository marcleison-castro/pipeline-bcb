WITH dolar AS (
SELECT
	DATEFROMPARTS(YEAR(data), MONTH(data), 1) as mes,
	valor,
	data,
	ROW_NUMBER() OVER(PARTITION BY DATEFROMPARTS(YEAR(data), MONTH(data), 1) ORDER BY data DESC) as rn
FROM 
	Fato_Indicador
WHERE codigo_serie = 1
)
SELECT
	mes,
	AVG(valor) as dolar_medio,
	MAX(CASE WHEN rn = 1 THEN valor END) as dolar_fechamento
FROM dolar
GROUP BY mes
ORDER BY mes

SELECT * FROM Fato_Indicador