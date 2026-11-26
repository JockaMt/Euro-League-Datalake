DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;

CREATE TABLE dw.dim_tempo (
  sk_tempo INT PRIMARY KEY,
  data DATE, dia INT, mes INT, ano INT, trimestre INT, dia_semana INT
);
CREATE TABLE dw.dim_time (
  sk_time SERIAL PRIMARY KEY, id_origem INT UNIQUE, nome TEXT, pais TEXT
);
CREATE TABLE dw.dim_competicao (
  sk_competicao SERIAL PRIMARY KEY, id_origem INT UNIQUE, nome TEXT, pais TEXT
);
CREATE TABLE dw.dim_local (
  sk_local SERIAL PRIMARY KEY, descricao VARCHAR(10) UNIQUE
);
CREATE TABLE dw.fato_partida_time (
  sk_tempo INT REFERENCES dw.dim_tempo,
  sk_time INT REFERENCES dw.dim_time,
  sk_adversario INT REFERENCES dw.dim_time,
  sk_competicao INT REFERENCES dw.dim_competicao,
  sk_local INT REFERENCES dw.dim_local,
  id_partida_origem INT,
  temporada INT, rodada VARCHAR(50),
  gols_pro INT, gols_contra INT, saldo_gols INT,
  vitoria INT, empate INT, derrota INT, pontos NUMERIC(4,1)
);