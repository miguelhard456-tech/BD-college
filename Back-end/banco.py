"""
banco.py - CAMADA DE ACESSO AO BANCO (ODBC + pyodbc)

Este é o ÚNICO arquivo que conversa com o PostgreSQL.
O front-end (app.py) só chama as funções deste arquivo.

Organização:
  1. Configuração e conexão
  2. Leitura (SELECT, WHERE, LIKE, BETWEEN, ORDER BY, NULL, DISTINCT)
  3. JOINs
  4. Agregações e GROUP BY / HAVING
  5. Conjuntos e subconsultas (UNION, INTERSECT, EXCEPT, IN, SOME, ALL, EXISTS)
  6. VIEWs
  7. FUNCTIONs
  8. PROCEDUREs (CALL)
  9. Escrita (INSERT, UPDATE, DELETE)
 10. Log (preenchido pelo TRIGGER)

ANTES DE USAR: defina a variável CAMP_SENHA (veja LEIA_ME.md).
"""

import pyodbc


# =====================================================================
# 1. CONFIGURAÇÃO E CONEXÃO
# =====================================================================

# Cada pessoa configura a sua máquina por variáveis de ambiente.
# Assim ninguém precisa editar o código. Se não definir, usa o valor padrão.
#   CAMP_DRIVER   -> nome do driver no odbcad32 (Windows: "PostgreSQL Unicode(x64)")
#   CAMP_SENHA    -> senha do usuário postgres (OBRIGATÓRIA)
#   CAMP_SERVIDOR, CAMP_BANCO, CAMP_USUARIO -> normalmente não mudam
import os

DRIVER = os.getenv("CAMP_DRIVER", "PostgreSQL Unicode(x64)")
SERVIDOR = os.getenv("CAMP_SERVIDOR", "localhost")
BANCO = os.getenv("CAMP_BANCO", "camp_dos_guri")
USUARIO = os.getenv("CAMP_USUARIO", "postgres")
SENHA = os.getenv("CAMP_SENHA", "")


def conectar():
    """Abre uma conexão ODBC com o PostgreSQL."""
    return pyodbc.connect(
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVIDOR};"
        f"DATABASE={BANCO};"
        f"UID={USUARIO};"
        f"PWD={SENHA};"
    )


def consultar(sql, parametros=()):
    """
    Executa um SELECT.
    Devolve uma lista de dicionários: [{"coluna": valor, ...}, ...]
    Assim o front-end sabe o nome de cada coluna.
    """
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(sql, parametros)
        colunas = [col[0] for col in cursor.description]
        return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]
    finally:
        conexao.close()


def executar(sql, parametros=()):
    """
    Executa INSERT, UPDATE, DELETE, CALL ou DDL e salva com commit.
    Devolve quantas linhas foram afetadas.
    """
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(sql, parametros)
        conexao.commit()
        return cursor.rowcount
    finally:
        conexao.close()


# =====================================================================
# 2. LEITURA: SELECT, WHERE, LIKE, BETWEEN, ORDER BY, NULL, DISTINCT
# =====================================================================

def listar_usuarios():
    """SELECT simples com ORDER BY."""
    return consultar(
        "SELECT id_usuario, nome, email, tipo_usuario, ativo "
        "FROM usuarios ORDER BY nome"
    )


def listar_modalidades():
    """SELECT simples."""
    return consultar("SELECT id_modalidade, nome, tipo_disputa FROM modalidades ORDER BY nome")


def listar_participantes():
    """SELECT simples com ORDER BY."""
    return consultar(
        "SELECT id_participante, nome, nickname, email "
        "FROM participantes ORDER BY nome"
    )


def filtrar_campeonatos(status=None, vagas_minimas=0):
    """
    WHERE com AND. O status é opcional.
    Se status for None, a condição do status não entra na consulta.
    """
    sql = "SELECT id_campeonato, nome, status, max_participantes FROM campeonatos WHERE max_participantes > ?"
    parametros = [vagas_minimas]
    if status:
        sql += " AND status = ?"
        parametros.append(status)
    sql += " ORDER BY nome"
    return consultar(sql, tuple(parametros))


def buscar_participantes_por_nickname(padrao):
    """
    LIKE: % = qualquer sequência, _ = uma letra.
    Ex.: 'Lucas%' começa com Lucas. '__a%' tem 'a' na 3ª letra.
    """
    return consultar(
        "SELECT id_participante, nickname, nome FROM participantes "
        "WHERE nickname LIKE ? ORDER BY nickname",
        (padrao,),
    )


def campeonatos_por_faixa_de_vagas(minimo, maximo):
    """BETWEEN: intervalo inclusivo."""
    return consultar(
        "SELECT nome, max_participantes FROM campeonatos "
        "WHERE max_participantes BETWEEN ? AND ? ORDER BY max_participantes",
        (minimo, maximo),
    )


def resultados_sem_observacao():
    """NULL: IS NULL encontra valores vazios."""
    return consultar(
        "SELECT id_resultado, id_partida, observacoes "
        "FROM resultados_partida WHERE observacoes IS NULL"
    )


def status_distintos():
    """DISTINCT: cada status aparece uma vez só."""
    return consultar("SELECT DISTINCT status FROM campeonatos ORDER BY status")


# =====================================================================
# 3. JOINs
# =====================================================================

def campeonatos_com_criador():
    """INNER JOIN: só campeonatos que têm criador correspondente."""
    return consultar(
        """
        SELECT c.nome AS campeonato, u.nome AS criador, m.nome AS modalidade,
               c.status, c.max_participantes
        FROM campeonatos c
        INNER JOIN usuarios u    ON c.id_criador = u.id_usuario
        INNER JOIN modalidades m ON c.id_modalidade = m.id_modalidade
        ORDER BY c.nome
        """
    )


def inscritos_por_campeonato():
    """LEFT JOIN: todos os campeonatos, mesmo os sem inscrição (0)."""
    return consultar(
        """
        SELECT c.nome AS campeonato, COUNT(i.id_inscricao) AS inscritos
        FROM campeonatos c
        LEFT JOIN inscricoes i ON c.id_campeonato = i.id_campeonato
        GROUP BY c.id_campeonato, c.nome
        ORDER BY c.nome
        """
    )


def participantes_sem_inscricao():
    """RIGHT JOIN: todos os participantes, com seed vazio se não tiver inscrição."""
    return consultar(
        """
        SELECT p.nome, p.nickname, i.seed
        FROM inscricoes i
        RIGHT JOIN participantes p ON i.id_participante = p.id_participante
        ORDER BY p.nome
        """
    )


def campeonatos_com_fases():
    """FULL OUTER JOIN: tudo dos dois lados. Campeonato sem fase aparece com fase vazia."""
    return consultar(
        """
        SELECT c.nome AS campeonato, f.nome AS fase
        FROM campeonatos c
        FULL OUTER JOIN fases f ON c.id_campeonato = f.id_campeonato
        ORDER BY c.nome
        """
    )


def inscricoes_detalhadas():
    """NATURAL JOIN: junta sozinho pela coluna de mesmo nome (id_participante)."""
    return consultar(
        "SELECT id_participante, nickname, id_campeonato, seed, status "
        "FROM inscricoes NATURAL JOIN participantes ORDER BY id_participante"
    )


def campeonato_de_cada_partida():
    """JOIN em cadeia: partidas -> rodadas -> fases -> campeonatos."""
    return consultar(
        """
        SELECT p.id_partida, c.nome AS campeonato, f.nome AS fase, r.nome AS rodada
        FROM partidas p
        JOIN rodadas r     ON p.id_rodada = r.id_rodada
        JOIN fases f       ON r.id_fase = f.id_fase
        JOIN campeonatos c ON f.id_campeonato = c.id_campeonato
        ORDER BY p.id_partida
        """
    )


# =====================================================================
# 4. AGREGAÇÕES, GROUP BY e HAVING
# =====================================================================

def estatisticas_campeonatos():
    """COUNT, SUM, AVG, MIN e MAX na mesma consulta."""
    return consultar(
        """
        SELECT COUNT(*) AS total_campeonatos,
               SUM(max_participantes) AS total_vagas,
               AVG(max_participantes) AS media_vagas,
               MIN(max_participantes) AS menor,
               MAX(max_participantes) AS maior
        FROM campeonatos
        """
    )[0]


def campeonatos_por_status():
    """GROUP BY: uma linha por status, com a contagem."""
    return consultar(
        "SELECT status, COUNT(*) AS total FROM campeonatos GROUP BY status ORDER BY status"
    )


def campeonatos_com_muitos_inscritos(minimo):
    """HAVING: filtra GRUPOS (depois do GROUP BY)."""
    return consultar(
        """
        SELECT c.nome AS campeonato, COUNT(*) AS inscritos
        FROM inscricoes i
        JOIN campeonatos c ON c.id_campeonato = i.id_campeonato
        GROUP BY c.id_campeonato, c.nome
        HAVING COUNT(*) >= ?
        ORDER BY inscritos DESC
        """,
        (minimo,),
    )


def inscricoes_por_mes():
    """Função de data (TO_CHAR) + GROUP BY: agrupa por ano-mês."""
    return consultar(
        """
        SELECT TO_CHAR(data_inscricao, 'YYYY-MM') AS mes, COUNT(*) AS inscricoes
        FROM inscricoes
        GROUP BY TO_CHAR(data_inscricao, 'YYYY-MM')
        ORDER BY mes
        """
    )


def vagas_restantes_por_campeonato():
    """Mistura JOIN, COUNT, GROUP BY e conta feita pelo banco."""
    return consultar(
        """
        SELECT c.nome AS campeonato,
               c.max_participantes AS vagas,
               COUNT(i.id_inscricao) AS inscritos,
               c.max_participantes - COUNT(i.id_inscricao) AS vagas_restantes
        FROM campeonatos c
        LEFT JOIN inscricoes i ON c.id_campeonato = i.id_campeonato
        GROUP BY c.id_campeonato, c.nome, c.max_participantes
        ORDER BY vagas_restantes DESC
        """
    )


# =====================================================================
# 5. CONJUNTOS E SUBCONSULTAS
# =====================================================================

def nomes_de_todos():
    """UNION: junta usuários e participantes, sem repetir nomes."""
    return consultar(
        "SELECT nome FROM usuarios UNION SELECT nome FROM participantes ORDER BY nome"
    )


def participantes_nos_dois_campeonatos(campeonato_a, campeonato_b):
    """INTERSECT: quem está nos dois campeonatos."""
    return consultar(
        """
        SELECT p.nome FROM participantes p
        WHERE p.id_participante IN (
            SELECT id_participante FROM inscricoes WHERE id_campeonato = ?
            INTERSECT
            SELECT id_participante FROM inscricoes WHERE id_campeonato = ?
        )
        ORDER BY p.nome
        """,
        (campeonato_a, campeonato_b),
    )


def participantes_so_no_primeiro(campeonato_a, campeonato_b):
    """EXCEPT: quem está no primeiro campeonato e NÃO está no segundo."""
    return consultar(
        """
        SELECT p.nome FROM participantes p
        WHERE p.id_participante IN (
            SELECT id_participante FROM inscricoes WHERE id_campeonato = ?
            EXCEPT
            SELECT id_participante FROM inscricoes WHERE id_campeonato = ?
        )
        ORDER BY p.nome
        """,
        (campeonato_a, campeonato_b),
    )


def participantes_com_inscricao_pendente():
    """IN com subconsulta."""
    return consultar(
        """
        SELECT nome FROM participantes
        WHERE id_participante IN (
            SELECT id_participante FROM inscricoes WHERE status = 'pendente'
        )
        ORDER BY nome
        """
    )


def participantes_do_campeonato_some(id_campeonato):
    """SOME (igual a ANY): igual a pelo menos um valor da lista."""
    return consultar(
        """
        SELECT nome FROM participantes
        WHERE id_participante = SOME (
            SELECT id_participante FROM inscricoes WHERE id_campeonato = ?
        )
        ORDER BY nome
        """,
        (id_campeonato,),
    )


def campeonatos_maiores_que_todos_finalizados():
    """ALL: maior que TODOS os valores da subconsulta."""
    return consultar(
        """
        SELECT nome, max_participantes FROM campeonatos
        WHERE max_participantes > ALL (
            SELECT max_participantes FROM campeonatos WHERE status = 'finalizado'
        )
        ORDER BY nome
        """
    )


def usuarios_que_criaram_campeonato():
    """EXISTS: usuários com pelo menos um campeonato."""
    return consultar(
        """
        SELECT u.nome FROM usuarios u
        WHERE EXISTS (SELECT 1 FROM campeonatos c WHERE c.id_criador = u.id_usuario)
        ORDER BY u.nome
        """
    )


def usuarios_sem_campeonato():
    """NOT EXISTS: usuários que não criaram nenhum campeonato."""
    return consultar(
        """
        SELECT u.nome FROM usuarios u
        WHERE NOT EXISTS (SELECT 1 FROM campeonatos c WHERE c.id_criador = u.id_usuario)
        ORDER BY u.nome
        """
    )


# =====================================================================
# 6. VIEWS (consultas salvas no banco)
# =====================================================================

def view_campeonatos_ativos():
    """Lê da VIEW campeonatos_ativos."""
    return consultar("SELECT * FROM campeonatos_ativos ORDER BY nome")


def view_partidas_detalhadas():
    """Lê da VIEW partidas_detalhadas (JOIN em cadeia já pronto)."""
    return consultar("SELECT * FROM partidas_detalhadas ORDER BY id_partida")


# =====================================================================
# 7. FUNCTIONS
# =====================================================================

def funcao_total_inscritos(id_campeonato):
    """
    Chama total_inscritos(id). Devolve um número.
    CAST evita erro de tipo entre inteiro comum e bigint.
    """
    return consultar(
        "SELECT total_inscritos(CAST(? AS INTEGER)) AS total", (id_campeonato,)
    )[0]["total"]


def funcao_categoria(max_participantes):
    """Chama categoria_campeonato(vagas). Devolve Grande, Médio ou Pequeno."""
    return consultar(
        "SELECT categoria_campeonato(CAST(? AS INTEGER)) AS categoria",
        (max_participantes,),
    )[0]["categoria"]


def funcao_listar_inscritos(id_campeonato):
    """Chama listar_inscritos(id): função que devolve uma TABELA."""
    return consultar(
        "SELECT * FROM listar_inscritos(CAST(? AS INTEGER))", (id_campeonato,)
    )


# =====================================================================
# 8. PROCEDURES (CALL)
# =====================================================================

def procedure_finalizar_campeonato(id_campeonato):
    """CALL finalizar_campeonato(id): muda o status para finalizado."""
    return executar(
        "CALL finalizar_campeonato(CAST(? AS INTEGER))", (id_campeonato,)
    )


def procedure_registrar_resultado(id_partida, placar_1, placar_2, vencedor):
    """
    CALL registrar_resultado(...): valida o placar, grava o resultado
    e marca a partida como finalizada. Se o placar for negativo, o banco
    devolve erro e nada é gravado.
    """
    return executar(
        "CALL registrar_resultado(CAST(? AS INTEGER), CAST(? AS INTEGER), "
        "CAST(? AS INTEGER), CAST(? AS INTEGER))",
        (id_partida, placar_1, placar_2, vencedor),
    )


# =====================================================================
# 9. ESCRITA: INSERT, UPDATE e DELETE
# =====================================================================

def inserir_usuario(nome, email, tipo_usuario):
    """INSERT em usuarios. O email é UNIQUE: repetido dá erro."""
    return executar(
        "INSERT INTO usuarios (nome, email, tipo_usuario, ativo) VALUES (?, ?, ?, TRUE)",
        (nome, email, tipo_usuario),
    )


def inserir_participante(nome, nickname, email):
    """INSERT em participantes. Nickname e email são UNIQUE: repetido dá erro."""
    return executar(
        "INSERT INTO participantes (nome, nickname, email) VALUES (?, ?, ?)",
        (nome, nickname, email),
    )


def criar_campeonato(nome, id_criador, id_modalidade, max_participantes):
    """INSERT em campeonatos com status inicial 'inscricoes'."""
    return executar(
        "INSERT INTO campeonatos (nome, id_criador, id_modalidade, status, "
        "max_participantes, data_criacao) "
        "VALUES (?, ?, ?, 'inscricoes', ?, CURRENT_DATE)",
        (nome, id_criador, id_modalidade, max_participantes),
    )


def inscrever_participante(id_campeonato, id_participante, seed):
    """
    INSERT em inscricoes.
    Pode dar erro de duas regras do banco:
      - UNIQUE: já está inscrito nesse campeonato
      - TRIGGER trg_limite_vagas: campeonato sem vagas
    """
    return executar(
        "INSERT INTO inscricoes (id_campeonato, id_participante, seed, status, data_inscricao) "
        "VALUES (?, ?, ?, 'pendente', CURRENT_DATE)",
        (id_campeonato, id_participante, seed),
    )


def atualizar_status_campeonato(id_campeonato, novo_status):
    """UPDATE: muda o status. O domínio aceita só três valores."""
    return executar(
        "UPDATE campeonatos SET status = ? WHERE id_campeonato = ?",
        (novo_status, id_campeonato),
    )


def atualizar_nome_participante(id_participante, novo_nome):
    """UPDATE: muda o nome de um participante."""
    return executar(
        "UPDATE participantes SET nome = ? WHERE id_participante = ?",
        (novo_nome, id_participante),
    )


def confirmar_inscricao(id_inscricao):
    """UPDATE: muda o status de uma inscrição para confirmada."""
    return executar(
        "UPDATE inscricoes SET status = 'confirmada' WHERE id_inscricao = ?",
        (id_inscricao,),
    )


def remover_participante(id_participante):
    """
    DELETE: apaga o participante.
    Falha se ele tiver inscrições (chave estrangeira), o que é uma proteção do banco.
    """
    return executar(
        "DELETE FROM participantes WHERE id_participante = ?", (id_participante,)
    )


def remover_inscricao(id_inscricao):
    """
    DELETE em inscricoes.
    Obs.: o organizador não tem essa permissão (REVOKE da seção 14 do SQL).
    Rodando como postgres funciona.
    """
    return executar("DELETE FROM inscricoes WHERE id_inscricao = ?", (id_inscricao,))


# =====================================================================
# 10. LOG (preenchido pelo TRIGGER trg_log_campeonatos)
# =====================================================================

def listar_log(limite=20):
    """Últimas alterações gravadas pelo trigger."""
    return consultar(
        "SELECT id_log, tabela, acao, data_hora FROM log_alteracoes "
        "ORDER BY id_log DESC LIMIT ?",
        (limite,),
    )


# =====================================================================
# 11. LISTAS PARA OS MENUS (dropdowns do front-end)
# =====================================================================

def listar_campeonatos_simples():
    """Id e nome de cada campeonato, para preencher dropdowns."""
    return consultar(
        "SELECT id_campeonato, nome FROM campeonatos ORDER BY id_campeonato"
    )


def listar_inscricoes_simples():
    """Cada inscrição com o apelido do participante e o campeonato, para dropdowns."""
    return consultar(
        """
        SELECT i.id_inscricao, p.nickname, c.nome AS campeonato
        FROM inscricoes i
        JOIN participantes p ON p.id_participante = i.id_participante
        JOIN campeonatos c   ON c.id_campeonato = i.id_campeonato
        ORDER BY i.id_inscricao
        """
    )


def listar_partidas_simples():
    """Id e número de cada partida, para dropdowns."""
    return consultar(
        "SELECT id_partida, 'Partida ' || numero_partida || ' (' || status || ')' AS descricao "
        "FROM partidas ORDER BY id_partida"
    )


def vagas_do_campeonato(id_campeonato):
    """Devolve o máximo de participantes de um campeonato (usado pela função categoria)."""
    return consultar(
        "SELECT max_participantes FROM campeonatos WHERE id_campeonato = ?",
        (id_campeonato,),
    )[0]["max_participantes"]
