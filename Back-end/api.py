"""
api.py - SERVIDOR DO SISTEMA (só biblioteca padrão do Python, sem framework)

Faz duas coisas:
  1. Entrega os arquivos da pasta static (index.html, app.js, estilo.css...).
  2. Recebe pedidos do JavaScript e chama as funções do banco.py.
     Responde sempre em JSON.

Rotas:
  GET  /                        -> index.html
  GET  /api/consulta/<nome>     -> leituras (parâmetros na URL: ?minimo=30&maximo=70)
  GET  /api/categoria/<id>      -> categoria do campeonato
  POST /api/escrita/<nome>      -> alterações (dados em JSON no corpo)

Como rodar:
    python api.py
    abra http://localhost:5000
"""

import json
import os
import re
from datetime import date, datetime
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import banco as b


PASTA_STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
TIPOS_ARQUIVO = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
}


# =====================================================================
# AJUDANTES
# =====================================================================

def limpar(valor):
    """Converte Decimal e datas para tipos que o JSON aceita."""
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
    """'' vira None (NULL no banco); texto de número vira número; o resto fica texto."""
    if valor is None or valor == "":
        return None
    if isinstance(valor, str) and valor.lstrip("-").isdigit():
        return int(valor)
    return valor


def mensagem_do_banco(erro):
    """Deixa só a parte útil da mensagem de erro do banco."""
    texto = erro.args[1] if len(erro.args) > 1 else str(erro)
    if "ERROR:" in texto:
        texto = texto.split("ERROR:", 1)[1]
    return texto.split("\n")[0].strip().rstrip(";")


def resposta_da_funcao(funcao):
    """Executa a função do banco.py. Devolve (status, corpo) prontos para JSON."""
    try:
        resultado = funcao()
        if not isinstance(resultado, (list, dict)):
            resultado = {"resultado": resultado}
        return 200, limpar(resultado)
    except Exception as erro:
        return 400, {"erro": mensagem_do_banco(erro)}


# =====================================================================
# MAPA: nome da URL -> função do banco.py
# =====================================================================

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
# SERVIDOR
# =====================================================================

class Handler(BaseHTTPRequestHandler):

    def _enviar_json(self, status, corpo):
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _enviar_arquivo(self, caminho_relativo):
        """Entrega um arquivo da pasta static. Impede sair dela (../)."""
        caminho = os.path.realpath(os.path.join(PASTA_STATIC, caminho_relativo))
        if not caminho.startswith(os.path.realpath(PASTA_STATIC) + os.sep) or not os.path.isfile(caminho):
            return self._enviar_json(404, {"erro": "Arquivo não encontrado"})
        extensao = os.path.splitext(caminho)[1].lower()
        with open(caminho, "rb") as arquivo:
            dados = arquivo.read()
        self.send_response(200)
        self.send_header("Content-Type", TIPOS_ARQUIVO.get(extensao, "application/octet-stream"))
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        url = urlparse(self.path)
        caminho = url.path

        if caminho == "/":
            return self._enviar_arquivo("index.html")

        if caminho.startswith("/api/consulta/"):
            nome = caminho[len("/api/consulta/"):]
            parametros = {chave: valores[0] for chave, valores in parse_qs(url.query).items()}
            if nome in CONSULTAS:
                return self._enviar_json(*resposta_da_funcao(CONSULTAS[nome]))
            if nome in CONSULTAS_COM_PARAMETROS:
                funcao, lista = CONSULTAS_COM_PARAMETROS[nome]
                valores = [normalizar(parametros.get(p)) for p in lista]
                return self._enviar_json(*resposta_da_funcao(lambda: funcao(*valores)))
            return self._enviar_json(404, {"erro": f"Consulta '{nome}' não existe"})

        casou = re.fullmatch(r"/api/categoria/(\d+)", caminho)
        if casou:
            id_campeonato = int(casou.group(1))

            def calcular():
                vagas = b.vagas_do_campeonato(id_campeonato)
                return {"categoria": b.funcao_categoria(vagas)}

            return self._enviar_json(*resposta_da_funcao(calcular))

        # Qualquer outro caminho: arquivo da pasta static (app.js, estilo.css, imagens)
        return self._enviar_arquivo(caminho.lstrip("/"))

    def do_POST(self):
        caminho = urlparse(self.path).path
        if not caminho.startswith("/api/escrita/"):
            return self._enviar_json(404, {"erro": "Rota não existe"})
        nome = caminho[len("/api/escrita/"):]
        if nome not in ESCRITAS:
            return self._enviar_json(404, {"erro": f"Operação '{nome}' não existe"})

        tamanho = int(self.headers.get("Content-Length", 0) or 0)
        try:
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
        except json.JSONDecodeError:
            dados = {}

        funcao, lista = ESCRITAS[nome]
        valores = [normalizar(dados.get(p)) for p in lista]

        def executar():
            funcao(*valores)
            return {"mensagem": "Operação realizada com sucesso."}

        return self._enviar_json(*resposta_da_funcao(executar))

    def log_message(self, formato, *argumentos):
        """Mostra no terminal cada pedido, no mesmo estilo do servidor de desenvolvimento."""
        print(f"{self.command} {self.path} -> {argumentos[1]}")


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("127.0.0.1", 5000), Handler)
    print("Servidor rodando em http://localhost:5000  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")