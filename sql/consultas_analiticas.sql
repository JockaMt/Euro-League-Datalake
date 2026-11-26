-- Consultas analíticas para Trino / Superset (camada Ouro).

-- Classificação de uma competição em uma temporada.
SELECT t.nome AS time,
       SUM(f.pontos) AS pontos,
       SUM(f.vitoria) AS vitorias,
       SUM(f.empate) AS empates,
       SUM(f.derrota) AS derrotas,
       SUM(f.saldo_gols) AS saldo_gols
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_competicao c ON f.sk_competicao = c.sk_competicao
JOIN hive.ouro.dim_time t ON f.sk_time = t.sk_time
WHERE c.nome LIKE '%Premier%' AND f.temporada = 2021
GROUP BY t.nome
ORDER BY pontos DESC, saldo_gols DESC
LIMIT 10;

-- Gols médios por temporada.
SELECT temporada,
       COUNT(*) AS linhas_time_partida,
       ROUND(AVG(gols_pro), 2) AS media_gols_por_time_partida
FROM hive.ouro.fato_partida_time
GROUP BY temporada
ORDER BY temporada;

-- Percentual de vitórias por local.
SELECT l.descricao,
       COUNT(*) AS jogos_time_partida,
       ROUND(AVG(CAST(f.vitoria AS DOUBLE)) * 100, 1) AS percentual_vitorias
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_local l ON f.sk_local = l.sk_local
GROUP BY l.descricao
ORDER BY percentual_vitorias DESC;

-- Gols médios por competição e país.
SELECT c.pais, c.nome,
       ROUND(AVG(f.gols_pro), 2) AS media_gols,
       COUNT(*) AS linhas_time_partida
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_competicao c ON f.sk_competicao = c.sk_competicao
GROUP BY c.pais, c.nome
ORDER BY c.pais, c.nome;

-- Confronto direto Real Madrid x Barcelona.
SELECT t.nome AS time,
       SUM(f.vitoria) AS vitorias,
       SUM(f.empate) AS empates,
       SUM(f.gols_pro) AS gols
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_time t ON f.sk_time = t.sk_time
JOIN hive.ouro.dim_time a ON f.sk_adversario = a.sk_time
WHERE LOWER(t.nome) LIKE '%real madrid%'
  AND LOWER(a.nome) LIKE '%barcelona%'
GROUP BY t.nome;

-- Gols por ano e trimestre.
SELECT tempo.ano, tempo.trimestre, SUM(f.gols_pro) AS gols
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_tempo tempo ON f.sk_tempo = tempo.sk_tempo
GROUP BY tempo.ano, tempo.trimestre
ORDER BY tempo.ano, tempo.trimestre;
