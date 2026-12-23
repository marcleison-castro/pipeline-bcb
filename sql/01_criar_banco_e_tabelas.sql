-- Criando o banco de dados
CREATE DATABASE PipelineBCB
GO

-- Selecionando o banco
USE PipelineBCB
GO

-- Script para criar as tabelas necessárias
CREATE TABLE Dim_Serie(
	codigo_serie INT NOT NULL,
	nome VARCHAR(100) NOT NULL,
	periodicidade VARCHAR(50) NOT NULL,
	unidade VARCHAR(50) NOT NULL,
	CONSTRAINT dim_serie_pk_codigo_serie PRIMARY KEY(codigo_serie)
)

CREATE TABLE Fato_Indicador(
	data DATE NOT NULL,
	codigo_serie INT NOT NULL,
	valor DECIMAL(18,6) NOT NULL,
	data_carga DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
	CONSTRAINT fato_indicador_codigo_data_pk PRIMARY KEY (codigo_serie, data),
	CONSTRAINT fato_indicador_codigo_serie_fk FOREIGN KEY (codigo_serie) REFERENCES Dim_Serie(codigo_serie)
)

INSERT INTO Dim_Serie(codigo_serie, nome, periodicidade, unidade)
VALUES
	(1, 'Dólar comercial (venda)', 'Diária', 'R$/US$'),
	(432, 'Selic meta (Copom)', 'Diária', '% a.a'),
	(433, 'IPCA mensal', 'Mensal', '% a.m')

SELECT codigo_serie, COUNT(*) FROM Fato_Indicador GROUP BY codigo_serie;