"""
api.py - SERVIDOR DO SISTEMA (Flask)

Ele faz duas coisas:
  1. Entrega a página HTML (static/index.html) para o navegador.
  2. Recebe pedidos do JavaScript (fetch) e chama as funções do banco.py.
     Devolve os resultados em JSON.

Fluxo:
  navegador (JavaScript) -> api.py (Flask) -> banco.py (ODBC) -> PostgreSQL
                                                  <- resultado (JSON) <-

Como rodar:
    pip install flask pyodbc
    python api.py
    depois abra no navegador: http://localhost:5000
"""

from datetime import date, datetime
from decimal import Decimal

from flask import Flask, jsonify, request

import banco as b


app = Flask(__name__, static_folder="static", static_url_path="")


# =====================================================================
# AJUDANTES
# =====================================================================

def limpar(valor):
    """
    Converte os tipos do Python para tipos que o JSON aceita.
    Decimal -> número, data -> texto. Faz isso dentro de listas e dicionários.
    """
    if isinstance(valor, list):
        return [limpar(v) for v in valor]
    if isinstance(valor, dict):
        return {chave: limpar(v) for chave, v in valor.items()}
    if isinstance(valor, Decimal):
        return round(float(valor), 2)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return valor


def normalizar(valor):
    """
    Valores vindos do navegador chegam como texto.
    '' vira None (campo vazio), '12' vira 12 (número), o resto fica como texto.
    """
    if valor is None or valor == "":
        return None
    if isinstance(valor, str) and valor.lstrip("-").isdigit():
        return int(valor)
    return valor


def mensagem_do_banco(erro):
    """
    Pega só a parte útil da mensagem de erro do banco.
    Ex.: 'duplicate key value violates unique constraint ...'
    """
    texto = erro.args[1] if len(erro.args) > 1 else str(erro)
    if "ERROR:" in texto:
        texto = texto.split("ERROR:", 1)[1]
    return texto.split("\n")[0].strip().rstrip(";")


def responder(funcao):
    """
    Executa a função do banco.py e devolve JSON.
    - Se der certo: 200 com o resultado.
    - Se o banco recusar (UNIQUE, CHECK, trigger, RAISE EXCEPTION): 400 com a mensagem.
    """
    try:
        resultado = funcao()
        if not isinstance(resultado, (list, dict)):
            # funções que devolvem um valor simples (ex.: um número)
            resultado = {"resultado": resultado}
        return jsonify(limpar(resultado))
    except Exception as erro:
        return jsonify(erro=mensagem_do_banco(erro)), 400


# =====================================================================
# MAPA: nome usado na URL -> função do banco.py
# =====================================================================

# Consultas sem parâmetros
CONSULTAS = {
    "usuarios": b.listar_usuarios,
    "modalidades": b.listar_modalidades,
    "participantes": b.listar_participantes,
    "status_distintos": b.status_distintos,
    "resultados_sem_observacao": b.resultados_sem_observacao,
    "campeonatos_com_criador": b.campeonatos_com_criador,
    "inscritos_por_campeonato": b.inscritos_por_campeonato,
    "participantes_sem_inscricao": b.participantes_sem_inscricao,
    "campeonatos_com_fases": b.campeonatos_com_fases,
    "inscricoes_detalhadas": b.inscricoes_detalhadas,
    "campeonato_de_cada_partida": b.campeonato_de_cada_partida,
    "estatisticas_campeonatos": b.estatisticas_campeonatos,
    "campeonatos_por_status": b.campeonatos_por_status,
    "inscricoes_por_mes": b.inscricoes_por_mes,
    "vagas_restantes_por_campeonato": b.vagas_restantes_por_campeonato,
    "nomes_de_todos": b.nomes_de_todos,
    "participantes_com_inscricao_pendente": b.participantes_com_inscricao_pendente,
    "campeonatos_maiores_que_todos_finalizados": b.campeonatos_maiores_que_todos_finalizados,
    "usuarios_que_criaram_campeonato": b.usuarios_que_criaram_campeonato,
    "usuarios_sem_campeonato": b.usuarios_sem_campeonato,
    "view_campeonatos_ativos": b.view_campeonatos_ativos,
    "view_partidas_detalhadas": b.view_partidas_detalhadas,
    "campeonatos_simples": b.listar_campeonatos_simples,
    "inscricoes_simples": b.listar_inscricoes_simples,
    "partidas_simples": b.listar_partidas_simples,
    "log": b.listar_log,
}

# Consultas com parâmetros: nome -> (função, lista de parâmetros na ordem)
CONSULTAS_COM_PARAMETROS = {
    "filtrar_campeonatos": (b.filtrar_campeonatos, ["status", "vagas_minimas"]),
    "buscar_participantes": (b.buscar_participantes_por_nickname, ["padrao"]),
    "faixa_vagas": (b.campeonatos_por_faixa_de_vagas, ["minimo", "maximo"]),
    "muitos_inscritos": (b.campeonatos_com_muitos_inscritos, ["minimo"]),
    "nos_dois_campeonatos": (b.participantes_nos_dois_campeonatos, ["campeonato_a", "campeonato_b"]),
    "so_no_primeiro": (b.participantes_so_no_primeiro, ["campeonato_a", "campeonato_b"]),
    "participantes_do_campeonato": (b.participantes_do_campeonato_some, ["id_campeonato"]),
    "total_inscritos": (b.funcao_total_inscritos, ["id_campeonato"]),
    "listar_inscritos": (b.funcao_listar_inscritos, ["id_campeonato"]),
}

# Escritas (INSERT, UPDATE, DELETE, CALL): nome -> (função, parâmetros)
ESCRITAS = {
    "inserir_usuario": (b.inserir_usuario, ["nome", "email", "tipo_usuario"]),
    "inserir_participante": (b.inserir_participante, ["nome", "nickname", "email"]),
    "criar_campeonato": (b.criar_campeonato, ["nome", "id_criador", "id_modalidade", "max_participantes"]),
    "inscrever_participante": (b.inscrever_participante, ["id_campeonato", "id_participante", "seed"]),
    "atualizar_status_campeonato": (b.atualizar_status_campeonato, ["id_campeonato", "novo_status"]),
    "atualizar_nome_participante": (b.atualizar_nome_participante, ["id_participante", "novo_nome"]),
    "confirmar_inscricao": (b.confirmar_inscricao, ["id_inscricao"]),
    "remover_participante": (b.remover_participante, ["id_participante"]),
    "remover_inscricao": (b.remover_inscricao, ["id_inscricao"]),
    "finalizar_campeonato": (b.procedure_finalizar_campeonato, ["id_campeonato"]),
    "registrar_resultado": (b.procedure_registrar_resultado, ["id_partida", "placar_1", "placar_2", "vencedor"]),
}


# =====================================================================
# ROTAS
# =====================================================================

@app.get("/")
def pagina_inicial():
    """Entrega a página HTML."""
    return app.send_static_file("index.html")


@app.get("/api/consulta/<nome>")
def consulta(nome):
    """Rotas de leitura (SELECT). Parâmetros vêm na URL: ?status=...&vagas_minimas=..."""
    if nome in CONSULTAS:
        return responder(CONSULTAS[nome])
    if nome in CONSULTAS_COM_PARAMETROS:
        funcao, parametros = CONSULTAS_COM_PARAMETROS[nome]
        valores = [normalizar(request.args.get(p)) for p in parametros]
        return responder(lambda: funcao(*valores))
    return jsonify(erro=f"Consulta '{nome}' não existe"), 404


@app.get("/api/categoria/<int:id_campeonato>")
def categoria(id_campeonato):
    """Função categoria_campeonato(): usa as vagas do campeonato."""
    def calcular():
        vagas = b.vagas_do_campeonato(id_campeonato)
        return {"categoria": b.funcao_categoria(vagas)}
    return responder(calcular)


@app.post("/api/escrita/<nome>")
def escrita(nome):
    """Rotas de escrita (INSERT, UPDATE, DELETE, CALL). Os dados vêm no corpo em JSON."""
    if nome not in ESCRITAS:
        return jsonify(erro=f"Operação '{nome}' não existe"), 404
    funcao, parametros = ESCRITAS[nome]
    dados = request.get_json(silent=True) or {}
    valores = [normalizar(dados.get(p)) for p in parametros]

    def executar():
        funcao(*valores)
        return {"mensagem": "Operação realizada com sucesso."}

    return responder(executar)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
