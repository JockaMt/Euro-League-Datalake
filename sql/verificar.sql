SHOW SCHEMAS IN hive;
SHOW TABLES IN hive.bronze;
SHOW TABLES IN hive.prata;
SHOW TABLES IN hive.ouro;

SELECT 'bronze_match' AS camada, COUNT(*) AS linhas
FROM hive.bronze.match;

SELECT 'prata_match' AS camada, COUNT(*) AS linhas
FROM hive.prata.match;

SELECT 'ouro_fato' AS camada, COUNT(*) AS linhas
FROM hive.ouro.fato_partida_time;

SELECT t.nome AS time, c.nome AS competicao,
       SUM(f.pontos) AS pontos, SUM(f.gols_pro) AS gols
FROM hive.ouro.fato_partida_time f
JOIN hive.ouro.dim_time t ON f.sk_time = t.sk_time
JOIN hive.ouro.dim_competicao c ON f.sk_competicao = c.sk_competicao
GROUP BY t.nome, c.nome
ORDER BY pontos DESC
LIMIT 10;
