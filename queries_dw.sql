-- Q1: Classificação de uma liga em uma temporada
SELECT t.nome AS time, SUM(f.pontos) pts, SUM(f.vitoria) v, SUM(f.empate) e,
       SUM(f.derrota) d, SUM(f.saldo_gols) saldo
FROM dw.fato_partida_time f
JOIN dw.dim_competicao c USING (sk_competicao)
JOIN dw.dim_time t USING (sk_time)
WHERE c.nome ILIKE '%premier%' AND f.temporada = 2021
GROUP BY t.nome ORDER BY pts DESC, saldo DESC LIMIT 10;

-- Q2: Média de gols por temporada
SELECT temporada, COUNT(*) linhas, ROUND(AVG(gols_pro),2) media_gols
FROM dw.fato_partida_time GROUP BY temporada ORDER BY temporada;

-- Q3: Aproveitamento por local
SELECT l.descricao, COUNT(*) jogos, ROUND(AVG(vitoria)*100,1) pct_vitorias
FROM dw.fato_partida_time f JOIN dw.dim_local l USING (sk_local)
GROUP BY l.descricao;

-- Q4: Média de gols por competição com ROLLUP por país
SELECT c.pais, c.nome, ROUND(AVG(f.gols_pro),2) media_gols, COUNT(*) linhas
FROM dw.fato_partida_time f JOIN dw.dim_competicao c USING (sk_competicao)
GROUP BY ROLLUP (c.pais, c.nome);

-- Q5: Confronto direto Real Madrid x Barcelona
SELECT t.nome, SUM(f.vitoria) vitorias, SUM(f.empate) empates, SUM(f.gols_pro) gols
FROM dw.fato_partida_time f
JOIN dw.dim_time t ON t.sk_time = f.sk_time
JOIN dw.dim_time a ON a.sk_time = f.sk_adversario
WHERE t.nome ILIKE '%real madrid%' AND a.nome ILIKE '%barcelona%'
GROUP BY t.nome;

-- Q6: Gols por ano e trimestre
SELECT tp.ano, tp.trimestre, SUM(f.gols_pro) gols
FROM dw.fato_partida_time f JOIN dw.dim_tempo tp USING (sk_tempo)
GROUP BY tp.ano, tp.trimestre ORDER BY tp.ano, tp.trimestre;