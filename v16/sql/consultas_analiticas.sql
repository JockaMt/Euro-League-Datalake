-- ============================================================
--  consultas_analiticas.sql
--  Queries prontas para Trino CLI e Superset
--
--  Use no Superset via: SQL Lab → New Query
--  Ou no CLI: docker exec -it trino trino
-- ============================================================


-- ══════════════════════════════════════════════════════════════
--  1. VISÃO GERAL — KPIs executivos
-- ══════════════════════════════════════════════════════════════
SELECT
    COUNT(DISTINCT cd_pedido)           AS total_pedidos,
    COUNT(*)                            AS total_itens,
    SUM(vl_liquido)                     AS receita_total,
    SUM(vl_desconto)                    AS total_descontos,
    SUM(vl_margem)                      AS margem_total,
    ROUND(AVG(pct_margem_real), 1)      AS margem_media_pct,
    ROUND(SUM(vl_liquido) /
          COUNT(DISTINCT cd_pedido), 2) AS ticket_medio
FROM hive.ouro.fato_vendas;


-- ══════════════════════════════════════════════════════════════
--  2. RECEITA POR MÊS — série temporal para gráfico de linha
-- ══════════════════════════════════════════════════════════════
SELECT
    t.ds_ano_mes                        AS mes,
    t.nm_mes                            AS nome_mes,
    t.nr_ano                            AS ano,
    COUNT(DISTINCT f.cd_pedido)         AS pedidos,
    ROUND(SUM(f.vl_liquido), 2)         AS receita,
    ROUND(SUM(f.vl_margem), 2)          AS margem,
    ROUND(AVG(f.pct_margem_real), 1)    AS margem_pct
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_tempo t ON f.sk_data = t.sk_data
GROUP BY t.ds_ano_mes, t.nm_mes, t.nr_ano, t.nr_mes
ORDER BY t.nr_ano, t.nr_mes;


-- ══════════════════════════════════════════════════════════════
--  3. RECEITA POR PRODUTO — ranking para gráfico de barras
-- ══════════════════════════════════════════════════════════════
SELECT
    p.nm_produto,
    p.nm_categoria,
    p.ds_subcategoria,
    SUM(f.vl_quantidade)                AS unidades_vendidas,
    ROUND(SUM(f.vl_liquido), 2)         AS receita_total,
    ROUND(SUM(f.vl_margem), 2)          AS margem_total,
    ROUND(AVG(f.pct_margem_real), 1)    AS margem_pct,
    ROUND(SUM(f.vl_liquido) * 100.0 /
          SUM(SUM(f.vl_liquido)) OVER (), 1) AS share_receita_pct
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
GROUP BY p.nm_produto, p.nm_categoria, p.ds_subcategoria
ORDER BY receita_total DESC
LIMIT 15;


-- ══════════════════════════════════════════════════════════════
--  4. RECEITA POR CATEGORIA — pizza / treemap
-- ══════════════════════════════════════════════════════════════
SELECT
    p.nm_categoria                      AS categoria,
    COUNT(DISTINCT f.cd_pedido)         AS pedidos,
    SUM(f.vl_quantidade)                AS unidades,
    ROUND(SUM(f.vl_liquido), 2)         AS receita,
    ROUND(AVG(f.pct_margem_real), 1)    AS margem_pct,
    ROUND(SUM(f.vl_liquido) * 100.0 /
          SUM(SUM(f.vl_liquido)) OVER (), 1) AS share_pct
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
GROUP BY p.nm_categoria
ORDER BY receita DESC;


-- ══════════════════════════════════════════════════════════════
--  5. RECEITA POR LOJA — mapa / ranking
-- ══════════════════════════════════════════════════════════════
SELECT
    l.nm_loja,
    l.nm_cidade,
    l.sg_estado,
    l.nm_regiao,
    COUNT(DISTINCT f.cd_pedido)         AS pedidos,
    SUM(f.vl_quantidade)                AS itens_vendidos,
    ROUND(SUM(f.vl_liquido), 2)         AS receita,
    ROUND(SUM(f.vl_margem), 2)          AS margem,
    ROUND(SUM(f.vl_liquido) / 
          COUNT(DISTINCT f.cd_pedido), 2) AS ticket_medio
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_loja l ON f.sk_loja = l.sk_loja
GROUP BY l.nm_loja, l.nm_cidade, l.sg_estado, l.nm_regiao
ORDER BY receita DESC;


-- ══════════════════════════════════════════════════════════════
--  6. RECEITA POR REGIÃO — agrupamento geográfico
-- ══════════════════════════════════════════════════════════════
SELECT
    l.nm_regiao                         AS regiao,
    COUNT(DISTINCT l.sk_loja)           AS qtd_lojas,
    COUNT(DISTINCT f.cd_pedido)         AS pedidos,
    ROUND(SUM(f.vl_liquido), 2)         AS receita,
    ROUND(SUM(f.vl_margem), 2)          AS margem,
    ROUND(SUM(f.vl_liquido) * 100.0 /
          SUM(SUM(f.vl_liquido)) OVER (), 1) AS share_pct
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_loja l ON f.sk_loja = l.sk_loja
GROUP BY l.nm_regiao
ORDER BY receita DESC;


-- ══════════════════════════════════════════════════════════════
--  7. FORMAS DE PAGAMENTO — mix de pagamento
-- ══════════════════════════════════════════════════════════════
SELECT
    pg.ds_grupo                         AS grupo,
    pg.ds_pagamento                     AS forma_pagamento,
    COUNT(DISTINCT f.cd_pedido)         AS pedidos,
    ROUND(SUM(f.vl_liquido), 2)         AS receita,
    ROUND(SUM(f.vl_desconto), 2)        AS total_descontos,
    ROUND(SUM(f.vl_liquido) * 100.0 /
          SUM(SUM(f.vl_liquido)) OVER (), 1) AS share_pct
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_tipo_pagamento pg ON f.sk_tipo_pagamento = pg.sk_tipo_pagamento
GROUP BY pg.ds_grupo, pg.ds_pagamento
ORDER BY receita DESC;


-- ══════════════════════════════════════════════════════════════
--  8. MATRIZ PRODUTO × REGIÃO — heatmap
-- ══════════════════════════════════════════════════════════════
SELECT
    p.nm_categoria                      AS categoria,
    l.nm_regiao                         AS regiao,
    ROUND(SUM(f.vl_liquido), 2)         AS receita
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
JOIN hive.ouro.dim_loja l    ON f.sk_loja    = l.sk_loja
GROUP BY p.nm_categoria, l.nm_regiao
ORDER BY p.nm_categoria, l.nm_regiao;


-- ══════════════════════════════════════════════════════════════
--  9. EVOLUÇÃO MENSAL POR CATEGORIA — linha múltipla
-- ══════════════════════════════════════════════════════════════
SELECT
    t.ds_ano_mes                        AS mes,
    p.nm_categoria                      AS categoria,
    ROUND(SUM(f.vl_liquido), 2)         AS receita
FROM hive.ouro.fato_vendas f
JOIN hive.ouro.dim_tempo t   ON f.sk_data    = t.sk_data
JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
GROUP BY t.ds_ano_mes, p.nm_categoria
ORDER BY t.ds_ano_mes, p.nm_categoria;


-- ══════════════════════════════════════════════════════════════
--  10. TOP 5 PRODUTOS POR REGIÃO — análise cruzada
-- ══════════════════════════════════════════════════════════════
WITH ranked AS (
    SELECT
        l.nm_regiao,
        p.nm_produto,
        ROUND(SUM(f.vl_liquido), 2) AS receita,
        ROW_NUMBER() OVER (
            PARTITION BY l.nm_regiao
            ORDER BY SUM(f.vl_liquido) DESC
        ) AS rank_regional
    FROM hive.ouro.fato_vendas f
    JOIN hive.ouro.dim_produto p ON f.sk_produto = p.sk_produto
    JOIN hive.ouro.dim_loja l    ON f.sk_loja    = l.sk_loja
    GROUP BY l.nm_regiao, p.nm_produto
)
SELECT nm_regiao, nm_produto, receita, rank_regional
FROM ranked
WHERE rank_regional <= 5
ORDER BY nm_regiao, rank_regional;


-- ══════════════════════════════════════════════════════════════
--  11. QUERY FEDERADA — cruza Ouro com fonte Postgres original
--      (requer catálogo postgres_fonte configurado no Trino)
-- ══════════════════════════════════════════════════════════════
SELECT
    f.vl_liquido,
    f.pct_margem_real,
    c.nome        AS nome_cliente,
    c.estado      AS estado_cliente,
    p.nome        AS produto,
    lj.nome       AS loja
FROM hive.ouro.fato_vendas f
JOIN postgres_fonte.public.clientes c  ON f.sk_produto = c.id   -- ajuste conforme a join correta
JOIN hive.ouro.dim_produto dp          ON f.sk_produto = dp.sk_produto
JOIN postgres_fonte.public.produtos p  ON dp.sk_produto = p.id
JOIN hive.ouro.dim_loja dl             ON f.sk_loja = dl.sk_loja
JOIN postgres_fonte.public.lojas lj    ON dl.sk_loja = lj.id
LIMIT 20;
