-- =====================================================================
-- OS CAMP DOS GURI - Banco de Dados (PostgreSQL)
--
-- COMO RODAR NO PGADMIN:
--   1) No banco "postgres", execute:
--        DROP DATABASE IF EXISTS camp_dos_guri;
--        CREATE DATABASE camp_dos_guri;
--   2) Abra um Query Tool conectado em "camp_dos_guri" e execute
--      este arquivo inteiro (Ctrl + Enter).
--   Para ver o resultado de UM SELECT, selecione-o e aperte F5.
-- =====================================================================


-- =====================================================================
-- 1. LIMPEZA (permite rodar o arquivo mais de uma vez)
-- =====================================================================

DROP TABLE IF EXISTS log_alteracoes, resultados_partida, partidas, rodadas,
                     fases, inscricoes, participantes, campeonatos,
                     modalidades, usuarios CASCADE;

DROP DOMAIN IF EXISTS dominio_status;


-- =====================================================================
-- 2. DOMÍNIO (tipo personalizado com regra)
--    Só aceita estes três status em campeonatos.
-- =====================================================================

CREATE DOMAIN dominio_status AS VARCHAR(50)
    CHECK (VALUE IN ('inscricoes', 'em_progresso', 'finalizado'));


-- =====================================================================
-- 3. TABELAS (CREATE TABLE)
-- =====================================================================

-- Quem cria os campeonatos (organizadores e administradores)
CREATE TABLE usuarios (
    id_usuario    SERIAL PRIMARY KEY,
    nome          VARCHAR(150) NOT NULL,
    email         VARCHAR(150) NOT NULL UNIQUE,
    tipo_usuario  VARCHAR(50)  NOT NULL,
    ativo         BOOLEAN DEFAULT TRUE
);

-- Tipos de campeonato (VGC, Casual, Torneio Rápido)
CREATE TABLE modalidades (
    id_modalidade SERIAL PRIMARY KEY,
    nome          VARCHAR(100) NOT NULL,
    tipo_disputa  VARCHAR(50)  NOT NULL,
    descricao     TEXT
);

-- Os campeonatos. Ligados a um criador e a uma modalidade.
CREATE TABLE campeonatos (
    id_campeonato     SERIAL PRIMARY KEY,
    nome              VARCHAR(200) NOT NULL,
    id_criador        INTEGER NOT NULL REFERENCES usuarios(id_usuario),
    id_modalidade     INTEGER NOT NULL REFERENCES modalidades(id_modalidade),
    status            dominio_status NOT NULL,
    max_participantes INTEGER NOT NULL,
    data_criacao      DATE DEFAULT CURRENT_DATE
);

-- Jogadores
CREATE TABLE participantes (
    id_participante SERIAL PRIMARY KEY,
    nome            VARCHAR(150) NOT NULL,
    nickname        VARCHAR(100) NOT NULL UNIQUE,
    email           VARCHAR(150) NOT NULL UNIQUE
);

-- Um participante inscrito em um campeonato (uma linha = uma inscrição)
CREATE TABLE inscricoes (
    id_inscricao    SERIAL PRIMARY KEY,
    id_campeonato   INTEGER NOT NULL REFERENCES campeonatos(id_campeonato),
    id_participante INTEGER NOT NULL REFERENCES participantes(id_participante),
    seed            INTEGER NOT NULL,
    status          VARCHAR(50) NOT NULL,
    data_inscricao  DATE DEFAULT CURRENT_DATE,
    UNIQUE (id_campeonato, id_participante)   -- ninguém se inscreve 2x no mesmo campeonato
);

-- Etapas do campeonato (Grupos, Quartas, Semi, Final)
CREATE TABLE fases (
    id_fase       SERIAL PRIMARY KEY,
    id_campeonato INTEGER NOT NULL REFERENCES campeonatos(id_campeonato),
    numero_fase   INTEGER NOT NULL,
    nome          VARCHAR(100) NOT NULL,
    tipo          VARCHAR(50)  NOT NULL,
    ordem         INTEGER NOT NULL
);

-- Rodadas dentro de cada fase
CREATE TABLE rodadas (
    id_rodada     SERIAL PRIMARY KEY,
    id_fase       INTEGER NOT NULL REFERENCES fases(id_fase),
    numero_rodada INTEGER NOT NULL,
    nome          VARCHAR(100) NOT NULL,
    ordem         INTEGER NOT NULL
);

-- Partidas: duas inscrições se enfrentam em uma rodada
CREATE TABLE partidas (
    id_partida      SERIAL PRIMARY KEY,
    id_rodada       INTEGER NOT NULL REFERENCES rodadas(id_rodada),
    id_inscricao_1  INTEGER NOT NULL REFERENCES inscricoes(id_inscricao),
    id_inscricao_2  INTEGER NOT NULL REFERENCES inscricoes(id_inscricao),
    numero_partida  INTEGER NOT NULL,
    status          VARCHAR(50) NOT NULL
);

-- Resultado de cada partida (uma partida tem no máximo um resultado)
CREATE TABLE resultados_partida (
    id_resultado       SERIAL PRIMARY KEY,
    id_partida         INTEGER NOT NULL UNIQUE REFERENCES partidas(id_partida),
    placar_lado_1      INTEGER NOT NULL,
    placar_lado_2      INTEGER NOT NULL,
    vencedor_inscricao INTEGER NOT NULL REFERENCES inscricoes(id_inscricao),
    observacoes        TEXT
);

-- Tabela de histórico (preenchida pelo TRIGGER da seção 8)
CREATE TABLE log_alteracoes (
    id_log     SERIAL PRIMARY KEY,
    tabela     VARCHAR(50),
    acao       VARCHAR(20),
    data_hora  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =====================================================================
-- 4. REGRAS (ALTER TABLE, CHECK, INDEX)
-- =====================================================================

-- CHECK: o máximo de participantes precisa ser maior que zero
ALTER TABLE campeonatos
    ADD CONSTRAINT ck_max_participantes CHECK (max_participantes > 0);

-- CHECK: uma partida não pode ter a mesma inscrição dos dois lados
ALTER TABLE partidas
    ADD CONSTRAINT ck_lados_diferentes CHECK (id_inscricao_1 <> id_inscricao_2);

-- INDEX: deixa as buscas por campeonato e por rodada mais rápidas
CREATE INDEX idx_inscricoes_campeonato ON inscricoes(id_campeonato);
CREATE INDEX idx_partidas_rodada       ON partidas(id_rodada);

-- CREATE ASSERTION: o PostgreSQL NÃO tem esse comando.
-- A regra "não pode haver mais inscrições que vagas" é feita com TRIGGER
-- (ver seção 8, trg_limite_vagas). Essa é a alternativa usada no projeto.


-- =====================================================================
-- 5. DADOS DE EXEMPLO (INSERT)
-- =====================================================================

INSERT INTO usuarios (nome, email, tipo_usuario, ativo) VALUES
    ('João Silva',   'joao.silva@example.com',   'criador', TRUE),
    ('Maria Santos', 'maria.santos@example.com', 'criador', TRUE),
    ('Pedro Admin',  'pedro.admin@example.com',  'admin',   TRUE);

INSERT INTO modalidades (nome, tipo_disputa, descricao) VALUES
    ('Pokémon VGC',     'competitivo', 'Competição oficial VGC'),
    ('Pokémon Casual',  'casual',      'Entre amigos, sem ranking'),
    ('Torneio Rápido',  'competitivo', 'Eliminação direta');

INSERT INTO campeonatos (nome, id_criador, id_modalidade, status, max_participantes, data_criacao) VALUES
    ('Campeonato VGC 2024', 1, 1, 'em_progresso', 64, '2026-10-01'),
    ('Torneio Casual',      2, 2, 'inscricoes',   32, '2026-10-05'),
    ('Mini Torneio',        1, 3, 'finalizado',   16, '2026-09-20');

INSERT INTO participantes (nome, nickname, email) VALUES
    ('Lucas Teixeira', 'LucasTrainer', 'lucas@example.com'),
    ('Ana Master',     'AnaMaster',    'ana@example.com'),
    ('Carlos Expert',  'CarlosExp',    'carlos@example.com'),
    ('Beatriz Pro',    'BeatrizPro',   'beatriz@example.com'),
    ('Diego Champ',    'DiegoChamp',   'diego@example.com'),
    ('Eduardo Novato', 'Novato',       'novato@example.com');   -- sem inscrição (usado no RIGHT JOIN)

INSERT INTO inscricoes (id_campeonato, id_participante, seed, status, data_inscricao) VALUES
    (1, 1, 1, 'confirmada', '2026-10-01'),   -- Lucas no VGC 2024
    (1, 2, 2, 'confirmada', '2026-10-02'),   -- Ana no VGC 2024
    (1, 3, 3, 'confirmada', '2026-10-02'),   -- Carlos no VGC 2024
    (1, 4, 4, 'confirmada', '2026-10-03'),   -- Beatriz no VGC 2024
    (2, 4, 1, 'pendente',   '2026-10-05'),   -- Beatriz no Torneio Casual
    (2, 5, 2, 'pendente',   '2026-10-05'),   -- Diego no Torneio Casual
    (3, 1, 1, 'confirmada', '2026-09-20');   -- Lucas no Mini Torneio

INSERT INTO fases (id_campeonato, numero_fase, nome, tipo, ordem) VALUES
    (1, 1, 'Grupos',      'grupos', 1),
    (1, 2, 'Quartofinal', 'mata',   2),
    (1, 3, 'Semifinal',   'mata',   3),
    (1, 4, 'Final',       'mata',   4);

INSERT INTO rodadas (id_fase, numero_rodada, nome, ordem) VALUES
    (1, 1, 'Rodada 1',       1),
    (1, 2, 'Rodada 2',       2),
    (2, 1, 'Quartofinal R1', 1),
    (3, 1, 'Semifinal R1',   1),
    (4, 1, 'Final R1',       1);

-- Todas as inscrições das partidas são do MESMO campeonato da rodada
INSERT INTO partidas (id_rodada, id_inscricao_1, id_inscricao_2, numero_partida, status) VALUES
    (1, 1, 2, 1, 'finalizada'),   -- Lucas x Ana (rodada 1, VGC 2024)
    (1, 3, 4, 2, 'finalizada'),   -- Carlos x Beatriz (rodada 1, VGC 2024)
    (2, 1, 3, 1, 'pendente');     -- Lucas x Carlos (rodada 2, VGC 2024)

INSERT INTO resultados_partida (id_partida, placar_lado_1, placar_lado_2, vencedor_inscricao, observacoes) VALUES
    (1, 2, 1, 1, NULL),                    -- Lucas venceu (sem observação)
    (2, 1, 2, 4, 'Virada na última rodada');  -- Beatriz venceu


-- =====================================================================
-- 6. CONSULTAS BÁSICAS (SELECT, WHERE, LIKE, BETWEEN, ORDER BY, NULL)
-- =====================================================================

-- SELECT: todas as colunas, e só algumas colunas
SELECT * FROM usuarios;
SELECT nome, email FROM usuarios;

-- WHERE: filtro simples e com duas condições
SELECT * FROM usuarios WHERE tipo_usuario = 'criador';
SELECT nome, max_participantes FROM campeonatos
WHERE status = 'em_progresso' AND max_participantes > 30;

-- LIKE: % = qualquer sequência de letras, _ = exatamente um caractere
SELECT nickname FROM participantes WHERE nickname LIKE 'Lucas%';
SELECT nome FROM participantes WHERE nome LIKE '_na%';

-- BETWEEN: intervalo (inclui os extremos 30 e 70)
SELECT nome, max_participantes FROM campeonatos
WHERE max_participantes BETWEEN 30 AND 70;

-- ORDER BY: ordem crescente (ASC) e decrescente (DESC)
SELECT nome FROM campeonatos ORDER BY nome ASC;
SELECT nome FROM participantes ORDER BY nome DESC;

-- NULL: valores sem informação
SELECT id_resultado, observacoes FROM resultados_partida
WHERE observacoes IS NULL;

-- DISTINCT: remove valores repetidos
SELECT DISTINCT status FROM campeonatos;


-- =====================================================================
-- 7. FUNÇÕES DE AGREGAÇÃO E GROUP BY (COUNT, SUM, AVG, MIN, MAX)
-- =====================================================================

SELECT COUNT(*) AS total_usuarios        FROM usuarios;
SELECT SUM(max_participantes) AS total_vagas FROM campeonatos;
SELECT AVG(max_participantes) AS media_vagas FROM campeonatos;
SELECT MIN(max_participantes) AS menor_torneio,
       MAX(max_participantes) AS maior_torneio
FROM campeonatos;

-- GROUP BY: uma linha por grupo
SELECT status, COUNT(*) AS total
FROM campeonatos
GROUP BY status;

-- HAVING: filtra os GRUPOS (campeonatos com 3 ou mais inscritos)
SELECT id_campeonato, COUNT(*) AS inscritos
FROM inscricoes
GROUP BY id_campeonato
HAVING COUNT(*) >= 3;


-- =====================================================================
-- 8. JOINS (INNER, LEFT, RIGHT, FULL, NATURAL)
-- =====================================================================

-- INNER JOIN: só aparece quem tem correspondência nas duas tabelas
SELECT c.nome AS campeonato, u.nome AS criador
FROM campeonatos c
INNER JOIN usuarios u ON c.id_criador = u.id_usuario;

-- LEFT JOIN: todos os campeonatos, inclusive os sem inscrições (0)
SELECT c.nome AS campeonato, COUNT(i.id_inscricao) AS inscritos
FROM campeonatos c
LEFT JOIN inscricoes i ON c.id_campeonato = i.id_campeonato
GROUP BY c.id_campeonato, c.nome
ORDER BY c.nome;

-- RIGHT JOIN: todos os participantes, inclusive o que não tem inscrição
SELECT p.nome, p.nickname, i.seed
FROM inscricoes i
RIGHT JOIN participantes p ON i.id_participante = p.id_participante;

-- FULL OUTER JOIN: tudo dos dois lados (campeonato sem fase aparece com NULL)
SELECT c.nome AS campeonato, f.nome AS fase
FROM campeonatos c
FULL OUTER JOIN fases f ON c.id_campeonato = f.id_campeonato;

-- NATURAL JOIN: junta sozinho pela coluna de mesmo nome (id_participante)
SELECT * FROM inscricoes NATURAL JOIN participantes;

-- JOIN em cadeia: de qual campeonato é cada partida?
-- partidas -> rodadas -> fases -> campeonatos
SELECT p.id_partida,
       c.nome AS campeonato,
       f.nome AS fase,
       r.nome AS rodada
FROM partidas p
JOIN rodadas r     ON p.id_rodada = r.id_rodada
JOIN fases f       ON r.id_fase = f.id_fase
JOIN campeonatos c ON f.id_campeonato = c.id_campeonato;


-- =====================================================================
-- 9. OPERAÇÕES DE CONJUNTO E SUBCONSULTAS
--    (UNION, INTERSECT, EXCEPT, IN, SOME, ALL, EXISTS, NOT EXISTS)
-- =====================================================================

-- UNION: junta os nomes das duas tabelas (sem repetir)
SELECT nome FROM usuarios
UNION
SELECT nome FROM participantes;

-- INTERSECT: quem está nos DOIS campeonatos (VGC 2024 e Torneio Casual)
SELECT id_participante FROM inscricoes WHERE id_campeonato = 1
INTERSECT
SELECT id_participante FROM inscricoes WHERE id_campeonato = 2;

-- EXCEPT: quem está no VGC 2024 mas NÃO está no Torneio Casual
SELECT id_participante FROM inscricoes WHERE id_campeonato = 1
EXCEPT
SELECT id_participante FROM inscricoes WHERE id_campeonato = 2;

-- Subconsulta com IN: participantes com inscrição pendente
SELECT nome FROM participantes
WHERE id_participante IN (SELECT id_participante FROM inscricoes
                          WHERE status = 'pendente');

-- SOME (igual a ANY): é igual a pelo menos um valor da lista
SELECT nome FROM participantes
WHERE id_participante = SOME (SELECT id_participante FROM inscricoes
                              WHERE id_campeonato = 2);

-- ALL: maior que TODOS os valores da lista (maior que os campeonatos finalizados)
SELECT nome, max_participantes FROM campeonatos
WHERE max_participantes > ALL (SELECT max_participantes FROM campeonatos
                               WHERE status = 'finalizado');

-- EXISTS: usuários que criaram pelo menos um campeonato
SELECT u.nome FROM usuarios u
WHERE EXISTS (SELECT 1 FROM campeonatos c WHERE c.id_criador = u.id_usuario);

-- NOT EXISTS: usuários que NÃO criaram nenhum campeonato
SELECT u.nome FROM usuarios u
WHERE NOT EXISTS (SELECT 1 FROM campeonatos c WHERE c.id_criador = u.id_usuario);


-- =====================================================================
-- 10. VIEWS (tabelas virtuais salvas)
-- =====================================================================

CREATE VIEW campeonatos_ativos AS
SELECT id_campeonato, nome, max_participantes
FROM campeonatos
WHERE status = 'em_progresso';

CREATE VIEW partidas_detalhadas AS
SELECT p.id_partida, c.nome AS campeonato, f.nome AS fase, r.nome AS rodada
FROM partidas p
JOIN rodadas r     ON p.id_rodada = r.id_rodada
JOIN fases f       ON r.id_fase = f.id_fase
JOIN campeonatos c ON f.id_campeonato = c.id_campeonato;

-- Usando as views como se fossem tabelas
SELECT * FROM campeonatos_ativos;
SELECT * FROM partidas_detalhadas;


-- =====================================================================
-- 11. FUNÇÕES (CREATE FUNCTION)
-- =====================================================================

-- Função SQL simples: devolve um número
CREATE OR REPLACE FUNCTION total_inscritos(p_campeonato INTEGER)
RETURNS INTEGER AS $$
    SELECT COUNT(*)::INTEGER FROM inscricoes WHERE id_campeonato = p_campeonato;
$$ LANGUAGE SQL;

-- Função PL/pgSQL com DECLARE, IF e ELSIF: devolve um texto
CREATE OR REPLACE FUNCTION categoria_campeonato(p_vagas INTEGER)
RETURNS TEXT AS $$
DECLARE
    categoria TEXT;
BEGIN
    IF p_vagas >= 50 THEN
        categoria := 'Grande';
    ELSIF p_vagas >= 20 THEN
        categoria := 'Médio';
    ELSE
        categoria := 'Pequeno';
    END IF;
    RETURN categoria;
END;
$$ LANGUAGE plpgsql;

-- Função que devolve uma TABELA
CREATE OR REPLACE FUNCTION listar_inscritos(p_campeonato INTEGER)
RETURNS TABLE (apelido VARCHAR, posicao_seed INTEGER, situacao VARCHAR) AS $$
BEGIN
    RETURN QUERY
    SELECT p.nickname, i.seed, i.status
    FROM inscricoes i
    JOIN participantes p ON p.id_participante = i.id_participante
    WHERE i.id_campeonato = p_campeonato
    ORDER BY i.seed;
END;
$$ LANGUAGE plpgsql;

-- Chamando as funções
SELECT nome, total_inscritos(id_campeonato) AS inscritos FROM campeonatos;
SELECT nome, categoria_campeonato(max_participantes) AS categoria FROM campeonatos;
SELECT * FROM listar_inscritos(1);


-- =====================================================================
-- 12. PROCEDURES (CREATE PROCEDURE + CALL)
-- =====================================================================

-- Procedure simples: finaliza um campeonato
CREATE OR REPLACE PROCEDURE finalizar_campeonato(p_campeonato INTEGER)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE campeonatos
    SET status = 'finalizado'
    WHERE id_campeonato = p_campeonato;
END;
$$;

-- Procedure com IF: valida o placar antes de salvar
CREATE OR REPLACE PROCEDURE registrar_resultado(
    p_partida  INTEGER,
    p_placar_1 INTEGER,
    p_placar_2 INTEGER,
    p_vencedor INTEGER
)
LANGUAGE plpgsql AS $$
BEGIN
    IF p_placar_1 < 0 OR p_placar_2 < 0 THEN
        RAISE EXCEPTION 'Placar não pode ser negativo';
    END IF;

    INSERT INTO resultados_partida
        (id_partida, placar_lado_1, placar_lado_2, vencedor_inscricao)
    VALUES
        (p_partida, p_placar_1, p_placar_2, p_vencedor);

    UPDATE partidas SET status = 'finalizada' WHERE id_partida = p_partida;
END;
$$;


-- =====================================================================
-- 13. TRIGGERS (ações automáticas)
-- =====================================================================

-- Função do trigger de histórico: grava cada alteração em campeonatos
CREATE OR REPLACE FUNCTION registra_log() RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO log_alteracoes (tabela, acao) VALUES (TG_TABLE_NAME, TG_OP);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_log_campeonatos
AFTER INSERT OR UPDATE OR DELETE ON campeonatos
FOR EACH ROW EXECUTE FUNCTION registra_log();

-- Função do trigger de vagas: impede inscrição além do limite
-- (é a alternativa ao CREATE ASSERTION, que o PostgreSQL não tem)
CREATE OR REPLACE FUNCTION verifica_vagas() RETURNS TRIGGER AS $$
DECLARE
    total_atual INTEGER;
    vagas       INTEGER;
BEGIN
    SELECT COUNT(*) INTO total_atual
    FROM inscricoes WHERE id_campeonato = NEW.id_campeonato;

    SELECT max_participantes INTO vagas
    FROM campeonatos WHERE id_campeonato = NEW.id_campeonato;

    IF total_atual >= vagas THEN
        RAISE EXCEPTION 'Campeonato % sem vagas', NEW.id_campeonato;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_limite_vagas
BEFORE INSERT ON inscricoes
FOR EACH ROW EXECUTE FUNCTION verifica_vagas();


-- =====================================================================
-- 14. PERMISSÕES (CREATE ROLE, GRANT, REVOKE)
-- =====================================================================

-- CREATE ROLE: cria o papel "organizador" (só se ainda não existir)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'organizador') THEN
        CREATE ROLE organizador NOLOGIN;
    END IF;
END
$$;

-- GRANT: o organizador pode ver campeonatos e participantes,
-- e inscrever pessoas (SELECT, INSERT, DELETE em inscricoes)
GRANT SELECT ON campeonatos, participantes TO organizador;
GRANT SELECT, INSERT, DELETE ON inscricoes TO organizador;

-- REVOKE: tira a permissão de apagar inscrições
REVOKE DELETE ON inscricoes FROM organizador;


-- =====================================================================
-- 15. DEMONSTRAÇÕES DE INSERT, UPDATE, DELETE, ALTER TABLE e DROP TABLE
--     (use um participante de teste e não deixa lixo no banco)
-- =====================================================================

-- INSERT, UPDATE e DELETE
INSERT INTO participantes (nome, nickname, email)
VALUES ('Teste Aluno', 'TesteAluno', 'teste@example.com');

UPDATE participantes
SET nome = 'Teste Aluno Editado'
WHERE nickname = 'TesteAluno';

DELETE FROM participantes WHERE nickname = 'TesteAluno';

-- ALTER TABLE e DROP TABLE (com uma tabela temporária só para a demonstração)
CREATE TABLE teste_temporario (
    id   SERIAL PRIMARY KEY,
    nota INTEGER
);

ALTER TABLE teste_temporario ADD COLUMN comentario VARCHAR(100);

DROP TABLE teste_temporario;

-- CALL: executa a procedure de finalizar.
-- O campeonato 3 já está 'finalizado', então esta chamada não muda nenhum dado.
CALL finalizar_campeonato(3);

-- Ver o log do trigger de campeonatos (pode estar vazio se nada foi alterado depois de criar o trigger):
SELECT * FROM log_alteracoes;