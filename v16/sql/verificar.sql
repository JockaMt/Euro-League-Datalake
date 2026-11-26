SHOW SCHEMAS IN hive;
SHOW TABLES IN hive.bronze;
SHOW TABLES IN hive.prata;
SHOW TABLES IN hive.ouro;
SELECT COUNT(*) AS fato FROM hive.ouro.fato_vendas;
SELECT nm_produto, ROUND(SUM(vl_liquido),2) AS receita
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
GROUP BY nm_produto ORDER BY receita DESC LIMIT 5;
