INSERT INTO dw.dim_time (id_origem, nome, pais)
SELECT t.id, t.name, NULL
FROM public.team t;

INSERT INTO dw.dim_competicao (id_origem, nome, pais)
SELECT comp.id, comp.name, c.name
FROM public.competition comp LEFT JOIN public.country c ON c.id = comp.country_id;

INSERT INTO dw.dim_local (descricao)
SELECT DISTINCT location FROM public.match WHERE location IS NOT NULL;

INSERT INTO dw.dim_tempo
SELECT DISTINCT TO_CHAR(match_date,'YYYYMMDD')::INT, match_date,
       EXTRACT(DAY FROM match_date), EXTRACT(MONTH FROM match_date),
       EXTRACT(YEAR FROM match_date), EXTRACT(QUARTER FROM match_date),
       EXTRACT(DOW FROM match_date)
FROM public.match WHERE match_date IS NOT NULL;

INSERT INTO dw.fato_partida_time
SELECT TO_CHAR(m.match_date,'YYYYMMDD')::INT,
       dt.sk_time, da.sk_time, dc.sk_competicao, dl.sk_local,
       m.id, m.season, m.round,
       m.team_score, m.opponent_score, m.team_score - m.opponent_score,
       (m.team_score > m.opponent_score)::INT,
       (m.team_score = m.opponent_score)::INT,
       (m.team_score < m.opponent_score)::INT,
       m.team_points
FROM public.match m
JOIN dw.dim_time dt ON dt.id_origem = m.team_id
JOIN dw.dim_time da ON da.id_origem = m.opponent_id
LEFT JOIN dw.dim_competicao dc ON dc.id_origem = m.competition_id
LEFT JOIN dw.dim_local dl ON dl.descricao = m.location
WHERE m.match_date IS NOT NULL;