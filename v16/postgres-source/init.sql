-- ============================================================
--  init.sql — Schema OLTP de Vendas
--  Banco: vendas_oltp (PostgreSQL)
--
--  Tabelas:
--    regioes, lojas, categorias_produto, produtos,
--    formas_pagamento, clientes, pedidos, itens_pedido
-- ============================================================

-- ── Schema ──────────────────────────────────────────────────

CREATE TABLE regioes (
    id          SERIAL PRIMARY KEY,
    nome        VARCHAR(40)  NOT NULL,
    sigla       CHAR(2)      NOT NULL
);

CREATE TABLE lojas (
    id          SERIAL PRIMARY KEY,
    codigo      VARCHAR(10)  NOT NULL UNIQUE,
    nome        VARCHAR(80)  NOT NULL,
    cidade      VARCHAR(60)  NOT NULL,
    estado      CHAR(2)      NOT NULL,
    cep         VARCHAR(10),
    id_regiao   INTEGER      REFERENCES regioes(id),
    dt_abertura DATE,
    fl_ativa    BOOLEAN      DEFAULT true
);

CREATE TABLE categorias_produto (
    id      SERIAL PRIMARY KEY,
    nome    VARCHAR(60) NOT NULL,
    codigo  VARCHAR(10) NOT NULL UNIQUE
);

CREATE TABLE produtos (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(20)    NOT NULL UNIQUE,
    nome            VARCHAR(120)   NOT NULL,
    id_categoria    INTEGER        REFERENCES categorias_produto(id),
    subcategoria    VARCHAR(60),
    preco_custo     NUMERIC(10,2)  NOT NULL,
    preco_venda     NUMERIC(10,2)  NOT NULL,
    unidade         VARCHAR(10)    DEFAULT 'UN',
    fl_ativo        BOOLEAN        DEFAULT true
);

CREATE TABLE formas_pagamento (
    id              SERIAL PRIMARY KEY,
    descricao       VARCHAR(60)  NOT NULL,
    tipo            VARCHAR(20)  NOT NULL,   -- CREDITO DEBITO PIX BOLETO DINHEIRO
    fl_parcelavel   BOOLEAN      DEFAULT false,
    max_parcelas    INTEGER      DEFAULT 1
);

CREATE TABLE clientes (
    id          SERIAL PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    email       VARCHAR(100),
    telefone    VARCHAR(20),
    cidade      VARCHAR(60),
    estado      CHAR(2),
    cep         VARCHAR(10),
    dt_cadastro DATE         DEFAULT CURRENT_DATE,
    fl_ativo    BOOLEAN      DEFAULT true
);

CREATE TABLE pedidos (
    id          SERIAL PRIMARY KEY,
    id_cliente  INTEGER      REFERENCES clientes(id),
    id_loja     INTEGER      REFERENCES lojas(id),
    dt_pedido   TIMESTAMP    NOT NULL DEFAULT NOW(),
    status      VARCHAR(20)  NOT NULL DEFAULT 'CONCLUIDO',
    total       NUMERIC(10,2)
);

CREATE TABLE itens_pedido (
    id                  SERIAL PRIMARY KEY,
    id_pedido           INTEGER        REFERENCES pedidos(id),
    id_produto          INTEGER        REFERENCES produtos(id),
    id_forma_pagamento  INTEGER        REFERENCES formas_pagamento(id),
    quantidade          INTEGER        NOT NULL,
    preco_unitario      NUMERIC(10,2)  NOT NULL,
    desconto            NUMERIC(10,2)  DEFAULT 0
);

-- ── Dados de referência ──────────────────────────────────────

INSERT INTO regioes (nome, sigla) VALUES
    ('Norte',        'NO'),
    ('Nordeste',     'NE'),
    ('Centro-Oeste', 'CO'),
    ('Sudeste',      'SE'),
    ('Sul',          'SU');

INSERT INTO lojas (codigo, nome, cidade, estado, id_regiao, dt_abertura) VALUES
    ('L001', 'Loja Manaus Centro',       'Manaus',         'AM', 1, '2018-03-10'),
    ('L002', 'Loja Belém Shopping',      'Belém',          'PA', 1, '2019-07-22'),
    ('L003', 'Loja Fortaleza Mar',       'Fortaleza',      'CE', 2, '2017-05-15'),
    ('L004', 'Loja Recife Boa Viagem',   'Recife',         'PE', 2, '2018-11-01'),
    ('L005', 'Loja Salvador Pelourinho', 'Salvador',       'BA', 2, '2016-09-05'),
    ('L006', 'Loja Brasília Asa Sul',    'Brasília',       'DF', 3, '2015-01-20'),
    ('L007', 'Loja Goiânia Bueno',       'Goiânia',        'GO', 3, '2020-02-14'),
    ('L008', 'Loja São Paulo Vila Olímpia','São Paulo',    'SP', 4, '2014-06-30'),
    ('L009', 'Loja Rio de Janeiro Barra','Rio de Janeiro', 'RJ', 4, '2015-08-12'),
    ('L010', 'Loja Curitiba Batel',      'Curitiba',       'PR', 5, '2017-04-18'),
    ('L011', 'Loja Porto Alegre Moinhos','Porto Alegre',   'RS', 5, '2016-10-25'),
    ('L012', 'Loja Belo Horizonte Savassi','Belo Horizonte','MG', 4, '2018-03-07');

INSERT INTO categorias_produto (nome, codigo) VALUES
    ('Eletrônicos',       'ELET'),
    ('Eletrodomésticos',  'EDOM'),
    ('Informática',       'INFO'),
    ('Celulares',         'CEL'),
    ('Acessórios',        'ACES');

INSERT INTO produtos (codigo, nome, id_categoria, subcategoria, preco_custo, preco_venda) VALUES
    -- Eletrônicos
    ('E001', 'Smart TV 50" 4K Samsung',      1, 'Televisores',      1800.00, 2999.00),
    ('E002', 'Smart TV 65" OLED LG',         1, 'Televisores',      3200.00, 5499.00),
    ('E003', 'Home Theater 5.1 Sony',        1, 'Áudio',             450.00,  899.00),
    ('E004', 'Soundbar JBL 2.1',             1, 'Áudio',             280.00,  549.00),
    ('E005', 'Câmera Digital Sony A6400',    1, 'Fotografia',       2100.00, 3799.00),
    ('E006', 'Drone DJI Mini 3',             1, 'Drones',           1200.00, 2199.00),
    -- Eletrodomésticos
    ('D001', 'Geladeira Brastemp 400L Frost Free', 2, 'Refrigeração', 1400.00, 2499.00),
    ('D002', 'Lavadora Consul 12kg',         2, 'Lavanderia',        750.00, 1399.00),
    ('D003', 'Micro-ondas Electrolux 31L',   2, 'Cozinha',           250.00,  499.00),
    ('D004', 'Ar-condicionado Split 12000 BTU', 2, 'Climatização',  900.00, 1799.00),
    ('D005', 'Fogão 5 bocas Consul',         2, 'Cozinha',           350.00,  699.00),
    ('D006', 'Aspirador Robô iRobot',        2, 'Limpeza',           800.00, 1499.00),
    -- Informática
    ('I001', 'Notebook Dell Inspiron 15',    3, 'Notebooks',        2200.00, 3799.00),
    ('I002', 'Notebook MacBook Air M2',      3, 'Notebooks',        5500.00, 8999.00),
    ('I003', 'Monitor Gamer 27" 144Hz',      3, 'Monitores',         700.00, 1299.00),
    ('I004', 'Desktop Gamer i7 RTX 4060',   3, 'Desktops',         3500.00, 5999.00),
    ('I005', 'SSD Samsung 1TB NVMe',         3, 'Armazenamento',     180.00,  349.00),
    ('I006', 'Roteador Wi-Fi 6 AX3000',     3, 'Redes',             200.00,  399.00),
    -- Celulares
    ('C001', 'iPhone 15 Pro 256GB',         4, 'Apple',            5000.00, 8499.00),
    ('C002', 'Samsung Galaxy S24 Ultra',    4, 'Samsung',          4200.00, 7199.00),
    ('C003', 'Motorola Edge 40 Pro',        4, 'Motorola',         1800.00, 2999.00),
    ('C004', 'Xiaomi Redmi Note 13 Pro',    4, 'Xiaomi',            700.00, 1299.00),
    ('C005', 'iPhone 14 128GB',             4, 'Apple',            3200.00, 5499.00),
    ('C006', 'Google Pixel 8',              4, 'Google',           2400.00, 3999.00),
    -- Acessórios
    ('A001', 'AirPods Pro 2ª Geração',      5, 'Fones',            1100.00, 1899.00),
    ('A002', 'Fone Sony WH-1000XM5',        5, 'Fones',             800.00, 1499.00),
    ('A003', 'Teclado Mecânico Keychron K2', 5, 'Periféricos',      350.00,  649.00),
    ('A004', 'Mouse Logitech MX Master 3',  5, 'Periféricos',       200.00,  399.00),
    ('A005', 'Webcam Logitech C920',        5, 'Periféricos',       180.00,  349.00),
    ('A006', 'Carregador MagSafe 15W',      5, 'Carregadores',       80.00,  179.00);

INSERT INTO formas_pagamento (descricao, tipo, fl_parcelavel, max_parcelas) VALUES
    ('Crédito à vista',     'CREDITO',  false, 1),
    ('Crédito 3x',          'CREDITO',  true,  3),
    ('Crédito 6x',          'CREDITO',  true,  6),
    ('Crédito 12x',         'CREDITO',  true,  12),
    ('Débito',              'DEBITO',   false, 1),
    ('PIX',                 'PIX',      false, 1),
    ('Boleto',              'BOLETO',   false, 1),
    ('Dinheiro',            'DINHEIRO', false, 1);

INSERT INTO clientes (nome, email, cidade, estado, dt_cadastro) VALUES
    ('Ana Souza',           'ana.souza@email.com',      'São Paulo',       'SP', '2022-01-10'),
    ('Carlos Lima',         'carlos.lima@email.com',    'Rio de Janeiro',  'RJ', '2022-02-15'),
    ('Maria Oliveira',      'maria.oli@email.com',      'Belo Horizonte',  'MG', '2022-03-20'),
    ('João Santos',         'joao.santos@email.com',    'Salvador',        'BA', '2022-04-05'),
    ('Patricia Costa',      'pat.costa@email.com',      'Fortaleza',       'CE', '2022-05-12'),
    ('Fernando Alves',      'fernando@email.com',       'Curitiba',        'PR', '2022-06-18'),
    ('Juliana Ferreira',    'ju.ferreira@email.com',    'Porto Alegre',    'RS', '2022-07-22'),
    ('Roberto Pereira',     'roberto.p@email.com',      'Recife',          'PE', '2022-08-30'),
    ('Camila Rodrigues',    'camila.r@email.com',       'Manaus',          'AM', '2022-09-14'),
    ('Diego Martins',       'diego.m@email.com',        'Brasília',        'DF', '2022-10-01'),
    ('Larissa Nascimento',  'larissa.n@email.com',      'Belém',           'PA', '2022-11-08'),
    ('Marcos Carvalho',     'marcos.c@email.com',       'Goiânia',         'GO', '2022-12-19'),
    ('Beatriz Gomes',       'beatriz.g@email.com',      'São Paulo',       'SP', '2023-01-03'),
    ('Thiago Barbosa',      'thiago.b@email.com',       'Rio de Janeiro',  'RJ', '2023-02-14'),
    ('Rafaela Ribeiro',     'rafaela.r@email.com',      'Campinas',        'SP', '2023-03-27'),
    ('Vinícius Teixeira',   'vinicius.t@email.com',     'São Paulo',       'SP', '2023-04-09'),
    ('Gabriela Mendes',     'gabriela.m@email.com',     'Florianópolis',   'SC', '2023-05-16'),
    ('Lucas Monteiro',      'lucas.m@email.com',        'Natal',           'RN', '2023-06-23'),
    ('Amanda Freitas',      'amanda.f@email.com',       'Maceió',          'AL', '2023-07-11'),
    ('Pedro Cardoso',       'pedro.c@email.com',        'Vitória',         'ES', '2023-08-04'),
    ('Isabela Araujo',      'isabela.a@email.com',      'São Paulo',       'SP', '2023-09-17'),
    ('Rodrigo Pinto',       'rodrigo.p@email.com',      'Curitiba',        'PR', '2023-10-29'),
    ('Fernanda Melo',       'fernanda.m@email.com',     'Porto Alegre',    'RS', '2023-11-06'),
    ('Gustavo Rocha',       'gustavo.r@email.com',      'Salvador',        'BA', '2023-12-15'),
    ('Natália Silva',       'natalia.s@email.com',      'Recife',          'PE', '2024-01-08'),
    ('Eduardo Lopes',       'eduardo.l@email.com',      'Belo Horizonte',  'MG', '2024-02-21'),
    ('Aline Cavalcante',    'aline.c@email.com',        'Fortaleza',       'CE', '2024-03-13'),
    ('Bruno Moreira',       'bruno.m@email.com',        'Manaus',          'AM', '2024-04-05'),
    ('Tatiana Braga',       'tatiana.b@email.com',      'Brasília',        'DF', '2024-05-19'),
    ('Henrique Dias',       'henrique.d@email.com',     'Rio de Janeiro',  'RJ', '2024-06-27');

-- ── Pedidos e Itens ──────────────────────────────────────────
-- Gera pedidos distribuídos ao longo de 2024

INSERT INTO pedidos (id_cliente, id_loja, dt_pedido, status, total) VALUES
    (1,  8,  '2024-01-05 10:30:00', 'CONCLUIDO', 0),
    (2,  9,  '2024-01-08 14:15:00', 'CONCLUIDO', 0),
    (3,  12, '2024-01-12 09:45:00', 'CONCLUIDO', 0),
    (4,  5,  '2024-01-15 16:20:00', 'CONCLUIDO', 0),
    (5,  3,  '2024-01-18 11:00:00', 'CANCELADO', 0),
    (6,  10, '2024-01-22 13:30:00', 'CONCLUIDO', 0),
    (7,  11, '2024-01-25 10:00:00', 'CONCLUIDO', 0),
    (8,  4,  '2024-01-28 15:45:00', 'CONCLUIDO', 0),
    (9,  1,  '2024-02-02 09:15:00', 'CONCLUIDO', 0),
    (10, 6,  '2024-02-05 14:00:00', 'CONCLUIDO', 0),
    (11, 2,  '2024-02-10 11:30:00', 'CONCLUIDO', 0),
    (12, 7,  '2024-02-14 16:45:00', 'CONCLUIDO', 0),
    (13, 8,  '2024-02-18 10:20:00', 'CONCLUIDO', 0),
    (14, 9,  '2024-02-22 13:15:00', 'DEVOLVIDO', 0),
    (15, 8,  '2024-02-26 09:00:00', 'CONCLUIDO', 0),
    (16, 8,  '2024-03-04 14:30:00', 'CONCLUIDO', 0),
    (17, 11, '2024-03-08 11:15:00', 'CONCLUIDO', 0),
    (18, 3,  '2024-03-12 15:00:00', 'CONCLUIDO', 0),
    (19, 4,  '2024-03-18 10:45:00', 'CONCLUIDO', 0),
    (20, 9,  '2024-03-22 13:00:00', 'CONCLUIDO', 0),
    (1,  8,  '2024-04-02 09:30:00', 'CONCLUIDO', 0),
    (3,  12, '2024-04-07 14:15:00', 'CONCLUIDO', 0),
    (5,  3,  '2024-04-11 11:00:00', 'CONCLUIDO', 0),
    (2,  9,  '2024-04-16 15:45:00', 'CONCLUIDO', 0),
    (6,  10, '2024-04-20 10:30:00', 'CONCLUIDO', 0),
    (8,  4,  '2024-05-03 13:15:00', 'CONCLUIDO', 0),
    (10, 6,  '2024-05-09 09:45:00', 'CONCLUIDO', 0),
    (12, 7,  '2024-05-14 14:00:00', 'CONCLUIDO', 0),
    (14, 9,  '2024-05-19 11:30:00', 'CANCELADO', 0),
    (16, 8,  '2024-05-24 15:15:00', 'CONCLUIDO', 0),
    (18, 3,  '2024-06-02 10:00:00', 'CONCLUIDO', 0),
    (20, 9,  '2024-06-07 13:45:00', 'CONCLUIDO', 0),
    (22, 10, '2024-06-12 09:30:00', 'CONCLUIDO', 0),
    (24, 5,  '2024-06-18 14:15:00', 'CONCLUIDO', 0),
    (26, 12, '2024-06-24 11:00:00', 'CONCLUIDO', 0),
    (28, 1,  '2024-07-03 15:30:00', 'CONCLUIDO', 0),
    (30, 6,  '2024-07-09 10:15:00', 'CONCLUIDO', 0),
    (1,  8,  '2024-07-15 13:00:00', 'CONCLUIDO', 0),
    (4,  5,  '2024-07-20 09:45:00', 'CONCLUIDO', 0),
    (7,  11, '2024-07-26 14:30:00', 'CONCLUIDO', 0),
    (9,  1,  '2024-08-02 11:15:00', 'CONCLUIDO', 0),
    (11, 2,  '2024-08-08 15:00:00', 'CONCLUIDO', 0),
    (13, 8,  '2024-08-13 10:45:00', 'CONCLUIDO', 0),
    (15, 8,  '2024-08-19 13:30:00', 'CONCLUIDO', 0),
    (17, 11, '2024-08-25 09:15:00', 'DEVOLVIDO', 0),
    (19, 4,  '2024-09-03 14:00:00', 'CONCLUIDO', 0),
    (21, 8,  '2024-09-09 11:45:00', 'CONCLUIDO', 0),
    (23, 10, '2024-09-15 15:30:00', 'CONCLUIDO', 0),
    (25, 4,  '2024-09-21 10:00:00', 'CONCLUIDO', 0),
    (27, 6,  '2024-09-27 13:15:00', 'CONCLUIDO', 0),
    (29, 7,  '2024-10-04 09:30:00', 'CONCLUIDO', 0),
    (2,  9,  '2024-10-10 14:15:00', 'CONCLUIDO', 0),
    (5,  3,  '2024-10-16 11:00:00', 'CONCLUIDO', 0),
    (8,  4,  '2024-10-22 15:45:00', 'CONCLUIDO', 0),
    (10, 6,  '2024-10-28 10:30:00', 'CONCLUIDO', 0),
    (12, 7,  '2024-11-04 13:15:00', 'CONCLUIDO', 0),
    (14, 9,  '2024-11-10 09:45:00', 'CONCLUIDO', 0),
    (16, 8,  '2024-11-15 14:00:00', 'CONCLUIDO', 0),
    (18, 3,  '2024-11-22 11:30:00', 'CANCELADO', 0),
    (20, 9,  '2024-11-28 15:15:00', 'CONCLUIDO', 0),
    (1,  8,  '2024-12-02 10:00:00', 'CONCLUIDO', 0),
    (3,  12, '2024-12-06 13:45:00', 'CONCLUIDO', 0),
    (6,  10, '2024-12-10 09:30:00', 'CONCLUIDO', 0),
    (9,  1,  '2024-12-14 14:15:00', 'CONCLUIDO', 0),
    (13, 8,  '2024-12-18 11:00:00', 'CONCLUIDO', 0),
    (17, 11, '2024-12-22 15:45:00', 'CONCLUIDO', 0),
    (21, 8,  '2024-12-26 10:30:00', 'CONCLUIDO', 0),
    (25, 4,  '2024-12-30 13:15:00', 'CONCLUIDO', 0);

INSERT INTO itens_pedido (id_pedido, id_produto, id_forma_pagamento, quantidade, preco_unitario, desconto) VALUES
    (1,  19, 4, 1, 8499.00, 0.00),
    (1,  25, 4, 1, 1899.00, 0.00),
    (2,  13, 3, 1, 3799.00, 150.00),
    (2,   4, 6, 2,  549.00, 0.00),
    (3,   1, 2, 1, 2999.00, 0.00),
    (3,  27, 6, 1,  649.00, 0.00),
    (4,   7, 6, 1, 2499.00, 0.00),
    (5,  21, 5, 1, 2999.00, 0.00),  -- cancelado
    (6,  14, 4, 1, 8999.00, 500.00),
    (7,  20, 3, 1, 7199.00, 300.00),
    (7,  26, 6, 1, 1499.00, 0.00),
    (8,  11, 6, 1,  699.00, 0.00),
    (8,  28, 5, 1,  399.00, 0.00),
    (9,  22, 4, 1, 2999.00, 0.00),
    (9,  29, 6, 1,  349.00, 0.00),
    (10, 16, 4, 1, 5999.00, 200.00),
    (10, 30, 6, 2,  179.00, 0.00),
    (11,  5, 3, 1, 3799.00, 0.00),
    (12, 23, 4, 2, 5499.00, 400.00),
    (12, 25, 4, 1, 1899.00, 100.00),
    (13,  2, 4, 1, 5499.00, 0.00),
    (13, 27, 5, 1,  649.00, 0.00),
    (14, 24, 3, 1, 3999.00, 0.00),  -- devolvido
    (15, 10, 2, 1, 1799.00, 0.00),
    (15,  9, 6, 1,  499.00, 0.00),
    (16, 19, 4, 1, 8499.00, 850.00),
    (16, 26, 4, 1, 1499.00, 0.00),
    (17,  8, 6, 1, 1399.00, 0.00),
    (17, 28, 5, 2,  399.00, 0.00),
    (18, 22, 3, 1, 2999.00, 150.00),
    (18, 29, 6, 1,  349.00, 0.00),
    (19,  3, 6, 1,  899.00, 0.00),
    (19, 28, 5, 1,  399.00, 0.00),
    (20, 13, 3, 1, 3799.00, 0.00),
    (20, 27, 5, 1,  649.00, 50.00),
    (21, 20, 4, 1, 7199.00, 0.00),
    (21, 25, 6, 1, 1899.00, 100.00),
    (22,  1, 2, 1, 2999.00, 0.00),
    (22,  4, 6, 1,  549.00, 0.00),
    (23, 21, 3, 1, 2999.00, 0.00),
    (24, 14, 4, 1, 8999.00, 0.00),
    (24, 30, 6, 3,  179.00, 0.00),
    (25, 17, 6, 2,  349.00, 0.00),
    (26,  7, 2, 1, 2499.00, 100.00),
    (27, 16, 4, 1, 5999.00, 0.00),
    (27, 26, 4, 1, 1499.00, 0.00),
    (28, 23, 4, 1, 5499.00, 0.00),
    (29, 19, 3, 1, 8499.00, 0.00),  -- cancelado
    (30, 10, 2, 1, 1799.00, 90.00),
    (30, 27, 5, 1,  649.00, 0.00),
    (31, 22, 3, 2, 2999.00, 200.00),
    (31, 29, 5, 1,  349.00, 0.00),
    (32, 20, 4, 1, 7199.00, 360.00),
    (32, 26, 4, 1, 1499.00, 0.00),
    (33, 15, 3, 1, 1299.00, 0.00),
    (33, 28, 6, 2,  399.00, 0.00),
    (34,  2, 4, 1, 5499.00, 0.00),
    (34, 25, 4, 1, 1899.00, 0.00),
    (35, 14, 4, 1, 8999.00, 900.00),
    (35, 30, 6, 2,  179.00, 0.00),
    (36, 19, 4, 1, 8499.00, 0.00),
    (36, 27, 5, 1,  649.00, 0.00),
    (37, 11, 6, 1,  699.00, 35.00),
    (37,  9, 5, 1,  499.00, 0.00),
    (38, 13, 3, 1, 3799.00, 190.00),
    (38, 26, 4, 1, 1499.00, 75.00),
    (39,  5, 3, 1, 3799.00, 0.00),
    (39, 28, 6, 1,  399.00, 0.00),
    (40, 20, 4, 1, 7199.00, 0.00),
    (40, 25, 4, 2, 1899.00, 0.00),
    (41,  7, 2, 1, 2499.00, 125.00),
    (41, 17, 6, 2,  349.00, 0.00),
    (42,  1, 6, 1, 2999.00, 0.00),
    (43, 19, 4, 1, 8499.00, 425.00),
    (43, 26, 4, 1, 1499.00, 0.00),
    (44, 22, 3, 1, 2999.00, 0.00),
    (44, 29, 6, 1,  349.00, 0.00),
    (45, 21, 3, 1, 2999.00, 0.00),  -- devolvido
    (46,  8, 2, 1, 1399.00, 0.00),
    (46, 15, 3, 1, 1299.00, 65.00),
    (47,  2, 4, 1, 5499.00, 275.00),
    (47, 30, 6, 2,  179.00, 0.00),
    (48, 23, 4, 1, 5499.00, 0.00),
    (48, 25, 4, 1, 1899.00, 95.00),
    (49, 16, 4, 1, 5999.00, 300.00),
    (50, 13, 3, 1, 3799.00, 0.00),
    (50, 27, 5, 1,  649.00, 0.00),
    (51,  6, 3, 1, 2199.00, 110.00),
    (51, 17, 6, 1,  349.00, 0.00),
    (52, 20, 4, 1, 7199.00, 360.00),
    (52, 26, 4, 1, 1499.00, 0.00),
    (53, 10, 2, 1, 1799.00, 0.00),
    (53, 28, 5, 1,  399.00, 0.00),
    (54, 19, 4, 1, 8499.00, 0.00),
    (54, 25, 4, 1, 1899.00, 0.00),
    (55, 14, 4, 1, 8999.00, 0.00),
    (55, 29, 5, 1,  349.00, 0.00),
    (56,  7, 2, 1, 2499.00, 0.00),
    (56,  9, 6, 1,  499.00, 0.00),
    (57, 22, 3, 2, 2999.00, 250.00),
    (57, 27, 5, 1,  649.00, 0.00),
    (58, 13, 4, 1, 3799.00, 0.00),  -- cancelado
    (59, 21, 3, 1, 2999.00, 150.00),
    (59, 28, 6, 1,  399.00, 0.00),
    (60, 19, 4, 1, 8499.00, 850.00),
    (60, 26, 4, 1, 1499.00, 75.00),
    (61,  2, 4, 1, 5499.00, 0.00),
    (61, 25, 4, 1, 1899.00, 0.00),
    (62,  1, 6, 1, 2999.00, 150.00),
    (62, 30, 5, 2,  179.00, 0.00),
    (63, 14, 4, 1, 8999.00, 450.00),
    (63, 27, 4, 1,  649.00, 0.00),
    (64, 20, 4, 1, 7199.00, 360.00),
    (64, 26, 4, 1, 1499.00, 0.00),
    (65, 16, 4, 1, 5999.00, 0.00),
    (65, 29, 6, 1,  349.00, 0.00),
    (66, 23, 4, 2, 5499.00, 550.00),
    (66, 25, 4, 1, 1899.00, 0.00),
    (67, 19, 4, 1, 8499.00, 0.00),
    (67, 27, 5, 1,  649.00, 0.00),
    (68, 13, 3, 1, 3799.00, 190.00),
    (68, 26, 4, 1, 1499.00, 0.00);

-- ── Atualiza o total dos pedidos ─────────────────────────────
UPDATE pedidos p
SET total = (
    SELECT COALESCE(SUM((i.quantidade * i.preco_unitario) - i.desconto), 0)
    FROM itens_pedido i
    WHERE i.id_pedido = p.id
);
