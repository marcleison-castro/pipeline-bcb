-- Criando o banco de dados
CREATE DATABASE PipelineBCB

-- Selecionando o banco
USE PipelineBCB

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
	valor REAL NOT NULL,
	data_carga DATETIME2 NOT NULL,
	CONSTRAINT fato_indicador_codigo_data_pk PRIMARY KEY (codigo_serie, data),
	CONSTRAINT fato_indicador_codigo_serie_fk FOREIGN KEY (codigo_serie) REFERENCES Dim_Serie(codigo_serie)
)