/*
 * app.js - JavaScript da página PokéLiga.
 *
 * Esta página conversa com o api.py (mesmo endereço, localhost:5000).
 * Cada bloco envia um pedido à API; a API chama o banco.py; o banco.py fala com o PostgreSQL.
 */


// =====================================================================
// 1. AJUDANTES
// =====================================================================

const $ = (seletor) => document.querySelector(seletor);

// Protege o texto antes de colocar na tela
function esc(valor) {
    return String(valor ?? "").replace(/[&<>"']/g, (c) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
}

// Faz o pedido à API. Se a API responder com erro, lança exceção com a mensagem do banco.
async function api(caminho, opcoes = {}) {
    const resposta = await fetch(caminho, opcoes);
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro desconhecido");
    return dados;
}

// Leitura: GET com parâmetros na URL
const consulta = (nome, parametros = {}) => {
    const busca = new URLSearchParams(parametros).toString();
    return api(`/api/consulta/${nome}${busca ? "?" + busca : ""}`);
};

// Escrita: POST com dados em JSON
const escrita = (nome, corpo) =>
    api(`/api/escrita/${nome}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(corpo),
    });

const BADGES = ["inscricoes", "em_progresso", "finalizado", "pendente", "confirmada"];
function badge(valor) {
    const classe = BADGES.includes(valor) ? valor : "neutro";
    return `<span class="badge ${classe}">${esc(valor)}</span>`;
}

// Mostra o campo "ativo" como Sim/Não e o status como badge
function celula(coluna, valor) {
    if (coluna === "status" || coluna === "situacao") return badge(valor);
    if (coluna === "ativo") return valor === true || valor === "1" || valor === 1 ? "Sim" : "Não";
    return esc(valor);
}

function tabela(linhas) {
    if (!linhas || linhas.length === 0) {
        return `<div class="msg aviso">Nenhum resultado encontrado.</div>`;
    }
    const colunas = Object.keys(linhas[0]);
    const cabeca = colunas.map((c) => `<th>${esc(c)}</th>`).join("");
    const corpo = linhas
        .map((l) => "<tr>" + colunas.map((c) => `<td>${celula(c, l[c])}</td>`).join("") + "</tr>")
        .join("");
    return `<div class="tabela-wrap"><table><thead><tr>${cabeca}</tr></thead><tbody>${corpo}</tbody></table></div>`;
}

function toast(texto, tipo = "ok") {
    const el = document.createElement("div");
    el.className = `toast ${tipo === "erro" ? "erro" : ""}`;
    el.textContent = texto;
    $("#toasts").appendChild(el);
    setTimeout(() => el.remove(), 4200);
}


// =====================================================================
// 2. CAMPOS DOS BLOCOS
// =====================================================================

const campoCampeonato = (nome = "id_campeonato", rotulo = "Campeonato") =>
    ({ nome, rotulo, lista: "campeonatos_simples", id: "id_campeonato", texto: "nome" });
const campoLista = (nome, rotulo, rota, id, texto) => ({ nome, rotulo, lista: rota, id, texto });
const campoTexto = (nome, rotulo, valor = "") => ({ nome, rotulo, tipo: "text", valor });
const campoNumero = (nome, rotulo, valor) => ({ nome, rotulo, tipo: "number", valor });
const campoOpcoes = (nome, rotulo, opcoes) => ({ nome, rotulo, opcoes });


// =====================================================================
// 3. ABAS E BLOCOS (cada bloco = uma função do banco, sem código SQL na tela)
// =====================================================================

const SECOES = [
    {
        titulo: "Campeonatos", eyebrow: "ABA 2 DE 9", icone: "🏆",
        subtitulo: "Filtros, criação, status e funções de campeonato.",
        blocos: [
            { titulo: "Filtrar campeonatos", desc: "Filtra por status e vagas mínimas.",
              campos: [campoOpcoes("status", "Status", ["", "inscricoes", "em_progresso", "finalizado"]),
                       campoNumero("vagas_minimas", "Mínimo de vagas", 0)],
              executar: (v) => consulta("filtrar_campeonatos", v) },
            { titulo: "Faixa de vagas", desc: "Campeonatos com vagas entre dois valores.",
              campos: [campoNumero("minimo", "Mínimo", 30), campoNumero("maximo", "Máximo", 70)],
              executar: (v) => consulta("faixa_vagas", v) },
            { titulo: "Criador e modalidade", desc: "Cada campeonato com o nome do criador e da modalidade.",
              executar: () => consulta("campeonatos_com_criador") },
            { titulo: "Criar campeonato", desc: "Começa com status 'inscricoes'.",
              campos: [campoTexto("nome", "Nome"),
                       campoLista("id_criador", "Criador", "usuarios", "id_usuario", "nome"),
                       campoLista("id_modalidade", "Modalidade", "modalidades", "id_modalidade", "nome"),
                       campoNumero("max_participantes", "Máx. participantes", 16)],
              botao: "Criar", executar: (v) => escrita("criar_campeonato", v) },
            { titulo: "Atualizar status", desc: "O status aceita só três valores.",
              campos: [campoCampeonato(),
                       campoOpcoes("novo_status", "Novo status", ["inscricoes", "em_progresso", "finalizado"])],
              botao: "Atualizar", executar: (v) => escrita("atualizar_status_campeonato", v) },
            { titulo: "Finalizar campeonato", desc: "Altera o banco. O trigger grava no log.",
              campos: [campoCampeonato()], botao: "Finalizar", perigo: true,
              executar: (v) => escrita("finalizar_campeonato", v) },
            { titulo: "Categoria do campeonato", desc: "Grande, médio ou pequeno, conforme as vagas.",
              campos: [campoCampeonato()], botao: "Calcular",
              executar: (v) => api(`/api/categoria/${v.id_campeonato}`) },
            { titulo: "Total de inscritos", desc: "Número de inscritos no campeonato.",
              campos: [campoCampeonato()], botao: "Calcular",
              executar: (v) => consulta("total_inscritos", v) },
        ],
    },
    {
        titulo: "Participantes", eyebrow: "ABA 3 DE 9", icone: "👥",
        subtitulo: "Cadastro e busca de jogadores.",
        blocos: [
            { titulo: "Lista de participantes", desc: "Todos os jogadores em ordem alfabética.",
              executar: () => consulta("participantes") },
            { titulo: "Buscar por apelido", desc: "Use % para qualquer sequência e _ para uma letra. Ex.: Lucas%.",
              campos: [campoTexto("padrao", "Padrão", "Lucas%")], botao: "Buscar",
              executar: (v) => consulta("buscar_participantes", v) },
            { titulo: "Cadastrar participante", desc: "Nickname e email não podem repetir. Teste com LucasTrainer.",
              campos: [campoTexto("nome", "Nome"), campoTexto("nickname", "Nickname"), campoTexto("email", "Email")],
              botao: "Cadastrar", executar: (v) => escrita("inserir_participante", v) },
            { titulo: "Participantes sem inscrição", desc: "Todos os jogadores, mesmo quem não está inscrito.",
              executar: () => consulta("participantes_sem_inscricao") },
            { titulo: "Atualizar nome", desc: "Muda o nome de um participante.",
              campos: [campoLista("id_participante", "Participante", "participantes", "id_participante", "nickname"),
                       campoTexto("novo_nome", "Novo nome")],
              botao: "Atualizar", executar: (v) => escrita("atualizar_nome_participante", v) },
            { titulo: "Remover participante", desc: "Não remove quem tem inscrição.",
              campos: [campoLista("id_participante", "Participante", "participantes", "id_participante", "nickname")],
              botao: "Remover", perigo: true, executar: (v) => escrita("remover_participante", v) },
        ],
    },
    {
        titulo: "Inscrições", eyebrow: "ABA 4 DE 9", icone: "📋",
        subtitulo: "Quem está em qual campeonato.",
        blocos: [
            { titulo: "Inscrições detalhadas", desc: "Inscrições com os dados do participante.",
              executar: () => consulta("inscricoes_detalhadas") },
            { titulo: "Inscrever participante", desc: "Recusado se já inscrito ou se o campeonato estiver lotado.",
              campos: [campoCampeonato(),
                       campoLista("id_participante", "Participante", "participantes", "id_participante", "nickname"),
                       campoNumero("seed", "Seed", 1)],
              botao: "Inscrever", executar: (v) => escrita("inscrever_participante", v) },
            { titulo: "Confirmar inscrição", desc: "Muda o status para confirmada.",
              campos: [campoLista("id_inscricao", "Inscrição", "inscricoes_simples", "id_inscricao", "nickname")],
              botao: "Confirmar", executar: (v) => escrita("confirmar_inscricao", v) },
            { titulo: "Remover inscrição", desc: "O organizador não tem essa permissão.",
              campos: [campoLista("id_inscricao", "Inscrição", "inscricoes_simples", "id_inscricao", "nickname")],
              botao: "Remover", perigo: true, executar: (v) => escrita("remover_inscricao", v) },
            { titulo: "Inscritos de um campeonato", desc: "Lista com apelido, seed e situação.",
              campos: [campoCampeonato()], botao: "Listar",
              executar: (v) => consulta("listar_inscritos", v) },
            { titulo: "Estão nos dois campeonatos", desc: "Participantes presentes nos dois campeonatos escolhidos.",
              campos: [campoCampeonato("campeonato_a", "Campeonato A"), campoCampeonato("campeonato_b", "Campeonato B")],
              botao: "Comparar", executar: (v) => consulta("nos_dois_campeonatos", v) },
            { titulo: "Só no primeiro campeonato", desc: "Estão no A e não estão no B.",
              campos: [campoCampeonato("campeonato_a", "Campeonato A"), campoCampeonato("campeonato_b", "Campeonato B")],
              botao: "Comparar", executar: (v) => consulta("so_no_primeiro", v) },
        ],
    },
    {
        titulo: "Partidas", eyebrow: "ABA 5 DE 9", icone: "⚔️",
        subtitulo: "Jogos, rodadas e resultados.",
        blocos: [
            { titulo: "Campeonato de cada partida", desc: "De qual campeonato, fase e rodada é cada partida.",
              executar: () => consulta("campeonato_de_cada_partida") },
            { titulo: "Partidas detalhadas", desc: "Visão salva no banco com os dados de cada partida.",
              executar: () => consulta("view_partidas_detalhadas") },
            { titulo: "Registrar resultado", desc: "Valida o placar e marca a partida como finalizada. Teste um placar negativo.",
              campos: [campoLista("id_partida", "Partida", "partidas_simples", "id_partida", "descricao"),
                       campoNumero("placar_1", "Placar lado 1", 0),
                       campoNumero("placar_2", "Placar lado 2", 0),
                       campoLista("vencedor", "Vencedor", "inscricoes_simples", "id_inscricao", "nickname")],
              botao: "Registrar", executar: (v) => escrita("registrar_resultado", v) },
            { titulo: "Resultados sem observação", desc: "Resultados com o campo de observação vazio.",
              executar: () => consulta("resultados_sem_observacao") },
        ],
    },
    {
        titulo: "Usuários", eyebrow: "ABA 6 DE 9", icone: "🧑‍💼",
        subtitulo: "Quem cria campeonatos e as modalidades.",
        blocos: [
            { titulo: "Lista de usuários", desc: "Todos os usuários em ordem alfabética.",
              executar: () => consulta("usuarios") },
            { titulo: "Cadastrar usuário", desc: "O email não pode repetir.",
              campos: [campoTexto("nome", "Nome"), campoTexto("email", "Email"),
                       campoOpcoes("tipo_usuario", "Tipo", ["criador", "admin"])],
              botao: "Cadastrar", executar: (v) => escrita("inserir_usuario", v) },
            { titulo: "Quem criou campeonato", desc: "Usuários com pelo menos um campeonato.",
              executar: () => consulta("usuarios_que_criaram_campeonato") },
            { titulo: "Quem não criou campeonato", desc: "Usuários sem nenhum campeonato.",
              executar: () => consulta("usuarios_sem_campeonato") },
            { titulo: "Modalidades", desc: "Tipos de campeonato disponíveis.",
              executar: () => consulta("modalidades") },
        ],
    },
    {
        titulo: "Relatórios", eyebrow: "ABA 7 DE 9", icone: "📊",
        subtitulo: "Resumos, contagens e análises por grupo.",
        blocos: [
            { titulo: "Resumo geral", desc: "Total, soma, média, menor e maior de vagas.",
              executar: () => consulta("estatisticas_campeonatos") },
            { titulo: "Campeonatos por status", desc: "Quantos campeonatos existem em cada status.",
              executar: () => consulta("campeonatos_por_status") },
            { titulo: "Campeonatos com muitos inscritos", desc: "Só os campeonatos com pelo menos N inscritos.",
              campos: [campoNumero("minimo", "Mínimo de inscritos", 3)], botao: "Buscar",
              executar: (v) => consulta("muitos_inscritos", v) },
            { titulo: "Inscritos por campeonato", desc: "Todos os campeonatos, com 0 quando não têm inscrição.",
              executar: () => consulta("inscritos_por_campeonato") },
            { titulo: "Inscrições por mês", desc: "Quantas inscrições foram feitas em cada mês.",
              executar: () => consulta("inscricoes_por_mes") },
            { titulo: "Vagas restantes", desc: "Quantas vagas ainda estão livres em cada campeonato.",
              executar: () => consulta("vagas_restantes_por_campeonato") },
        ],
    },
    {
        titulo: "Consultas avançadas", eyebrow: "ABA 8 DE 9", icone: "🧠",
        subtitulo: "Junções completas, listas combinadas e comparações.",
        blocos: [
            { titulo: "Campeonatos com fases", desc: "Todos os campeonatos e todas as fases, mesmo sem correspondência.",
              executar: () => consulta("campeonatos_com_fases") },
            { titulo: "Nomes de todos", desc: "Nomes de usuários e participantes, sem repetir.",
              executar: () => consulta("nomes_de_todos") },
            { titulo: "Participantes com inscrição pendente", desc: "Jogadores que ainda não foram confirmados.",
              executar: () => consulta("participantes_com_inscricao_pendente") },
            { titulo: "Participantes de um campeonato", desc: "Jogadores de pelo menos uma inscrição no campeonato escolhido.",
              campos: [campoCampeonato()], botao: "Buscar",
              executar: (v) => consulta("participantes_do_campeonato", v) },
            { titulo: "Maiores que os finalizados", desc: "Campeonatos com mais vagas que todos os finalizados.",
              executar: () => consulta("campeonatos_maiores_que_todos_finalizados") },
            { titulo: "Status distintos", desc: "Cada status aparece uma vez.",
              executar: () => consulta("status_distintos") },
        ],
    },
    {
        titulo: "Log", eyebrow: "ABA 9 DE 9", icone: "📜",
        subtitulo: "Histórico preenchido automaticamente pelo banco.",
        blocos: [
            { titulo: "Histórico de alterações", desc: "Registrado sempre que um campeonato é inserido, alterado ou apagado.",
              executar: () => consulta("log") },
        ],
    },
];


// =====================================================================
// 4. MONTAGEM DOS BLOCOS
// =====================================================================

function criarBloco(cfg) {
    const bloco = document.createElement("section");
    bloco.className = "bloco";

    const campos = (cfg.campos || []).map((c) => {
        if (c.opcoes) {
            const itens = c.opcoes.map((o) => `<option value="${esc(o)}">${esc(o || "(todos)")}</option>`).join("");
            return `<label class="campo">${esc(c.rotulo)}<select data-nome="${c.nome}">${itens}</select></label>`;
        }
        if (c.lista) {
            return `<label class="campo">${esc(c.rotulo)}<select data-nome="${c.nome}" data-lista="${c.lista}" data-id="${c.id}" data-texto="${c.texto}"></select></label>`;
        }
        return `<label class="campo">${esc(c.rotulo)}<input data-nome="${c.nome}" type="${c.tipo || "text"}" value="${esc(c.valor ?? "")}"></label>`;
    }).join("");

    bloco.innerHTML = `
        <h3>${esc(cfg.titulo)}</h3>
        ${cfg.desc ? `<p class="desc">${esc(cfg.desc)}</p>` : ""}
        ${campos ? `<div class="campos">${campos}</div>` : ""}
        ${cfg.campos ? `<button class="botao ${cfg.perigo ? "perigo" : ""}">${esc(cfg.botao || "Executar")}</button>` : ""}
        <div class="resultado"></div>
    `;

    bloco.querySelectorAll("select[data-lista]").forEach(preencherLista);

    const botao = bloco.querySelector("button");
    const area = bloco.querySelector(".resultado");

    const executarBloco = async () => {
        const valores = {};
        bloco.querySelectorAll("[data-nome]").forEach((el) => (valores[el.dataset.nome] = el.value));
        area.innerHTML = `<div class="carregando">Consultando o banco...</div>`;
        try {
            const dados = await cfg.executar(valores);
            if (dados.mensagem) {
                area.innerHTML = `<div class="msg ok">✓ ${esc(dados.mensagem)}</div>`;
                toast(dados.mensagem);
            } else if (dados.resultado !== undefined) {
                area.innerHTML = tabela([{ resultado: dados.resultado }]);
            } else if (dados.categoria !== undefined) {
                area.innerHTML = `<div class="msg ok">Categoria: <strong>${esc(dados.categoria)}</strong></div>`;
            } else {
                area.innerHTML = tabela(Array.isArray(dados) ? dados : [dados]);
            }
        } catch (erro) {
            area.innerHTML = `<div class="msg erro">⚠ O banco recusou: ${esc(erro.message)}</div>`;
            toast(erro.message, "erro");
        }
    };

    if (botao) botao.addEventListener("click", executarBloco);
    // Blocos sem campos mostram os dados logo ao abrir a aba
    else executarBloco();

    return bloco;
}

async function preencherLista(select) {
    try {
        const linhas = await consulta(select.dataset.lista);
        select.innerHTML = linhas
            .map((l) => `<option value="${esc(l[select.dataset.id])}">${esc(l[select.dataset.texto])}</option>`)
            .join("");
    } catch (erro) {
        select.innerHTML = `<option value="">Erro ao carregar</option>`;
    }
}


// =====================================================================
// 5. PAINEL (aba 1): segue a imagem de referência, com dados reais
// =====================================================================

const ORDEM_STATUS = ["em_progresso", "inscricoes", "finalizado"];
const COR_STATUS = { em_progresso: "#2563eb", inscricoes: "#f59e0b", finalizado: "#10b981" };

async function montarPainel(conteudo) {
    conteudo.innerHTML = `<div class="carregando">Carregando o painel...</div>`;
    const titulo = document.getElementById("titulo");
    try {
        const [est, porStatus, ativos, lista] = await Promise.all([
            consulta("estatisticas_campeonatos"),
            consulta("campeonatos_por_status"),
            consulta("view_campeonatos_ativos"),
            consulta("campeonatos_com_criador"),
        ]);

        // Logo no lugar do título "Painel" (se logo.png não existir, mostra o texto)
        titulo.innerHTML = `<img class="logo-painel" src="logo.png" alt="Pokémon Trading Card Game" onerror="this.outerHTML='Painel'">`;

        const modalidadeDe = (nome) => lista.find((c) => c.campeonato === nome)?.modalidade || "";
        const contagem = ORDEM_STATUS.map((s) => porStatus.find((r) => r.status === s)?.total || 0);
        const maior = Math.max(...contagem, 1);
        const destaque = ativos[0] || lista[0];
        const nomeDestaque = destaque?.nome || destaque?.campeonato || "Nenhum campeonato em andamento";
        const vagasDestaque = destaque?.max_participantes ?? destaque?.max ?? 0;

        conteudo.innerHTML = `
            <div class="banner">
                <span class="selo">TEMPORADA 2026 · LIGA POKÉLIGA</span>
                <h2>Os campeonatos da liga em um só painel</h2>
                <p>Acompanhe inscrições, vagas e resultados. Cada tela mostra o comando SQL que está rodando no banco.</p>
                <div class="botoes">
                    <button class="btn-branco" data-ir="1">Ver campeonatos</button>
                    <button class="btn-contorno" data-ir="6">Abrir relatórios</button>
                </div>
            </div>

            <div class="cards">
                <div class="card-num"><div><small>Total de campeonatos</small><strong>${est.total_campeonatos}</strong></div><div class="ico" style="background:var(--vermelho-claro);color:var(--vermelho)">🏆</div></div>
                <div class="card-num"><div><small>Média de vagas</small><strong>${Number(est.media_vagas).toFixed(1)}</strong></div><div class="ico" style="background:var(--azul-claro);color:var(--azul)">▦</div></div>
                <div class="card-num"><div><small>Maior nº de vagas</small><strong>${est.maior}</strong></div><div class="ico" style="background:var(--verde-claro);color:var(--verde)">↑</div></div>
                <div class="card-num"><div><small>Menor nº de vagas</small><strong>${est.menor}</strong></div><div class="ico" style="background:var(--amarelo-claro);color:var(--amarelo)">↓</div></div>
            </div>

            <div class="grade-painel">
                <div class="painel-caixa">
                    <h3>Campeonatos por status</h3>
                    <div class="grafico">
                        ${ORDEM_STATUS.map((s, i) => `
                            <div class="barra-col">
                                <div class="barra" style="height:${(contagem[i] / maior) * 100}%;background:${COR_STATUS[s]}"></div>
                                <div class="barra-rotulo">${s}</div>
                            </div>`).join("")}
                    </div>
                </div>

                <div class="painel-caixa">
                    <h3>Campeonatos ativos</h3>
                    <div class="lista-ativos">
                        ${lista.map((c) => `
                            <div class="item">
                                <div><b title="${esc(c.campeonato)}">${esc(c.campeonato)}</b><small>${esc(c.modalidade)} · ${c.max_participantes} vagas</small></div>
                                ${badge(c.status)}
                            </div>`).join("")}
                    </div>
                </div>

                <div class="painel-caixa destaque">
                    <div>
                        <div class="selo">EM ANDAMENTO AGORA</div>
                        <h4>${esc(nomeDestaque)}</h4>
                        <div class="sub">${esc(modalidadeDe(nomeDestaque))}</div>
                    </div>
                    <div class="rodape">
                        <span class="chip">👥 ${vagasDestaque} vagas</span>
                        <span class="chip branco">em_progresso</span>
                    </div>
                </div>
            </div>

            <p class="rodape-fonte">Dados simulados com os valores do banco. Fonte: <code>estatisticas_campeonatos</code>, <code>campeonatos_por_status</code>, <code>view_campeonatos_ativos</code>.</p>
        `;

        conteudo.querySelectorAll("[data-ir]").forEach((b) =>
            b.addEventListener("click", () => mostrarAba(Number(b.dataset.ir))));
    } catch (erro) {
        titulo.textContent = "Painel";
        conteudo.innerHTML = `<div class="msg erro">⚠ Não foi possível carregar o painel: ${esc(erro.message)}</div>`;
    }
}


// =====================================================================
// 6. MENU E NAVEGAÇÃO
// =====================================================================

const ICONES_MENU = ["▦", "🏆", "👥", "📋", "⚔️", "🧑‍💼", "📊", "🧠", "📜"];
const ABAS = [
    { titulo: "Painel", subtitulo: "Visão geral dos campeonatos da liga.", eyebrow: "ABA 1 DE 9" },
    ...SECOES.map((s) => ({ titulo: s.titulo, subtitulo: s.subtitulo, eyebrow: s.eyebrow })),
];

function montarMenu() {
    const menu = $("#menu");
    ABAS.forEach((aba, i) => {
        const botao = document.createElement("button");
        botao.innerHTML = `<span class="icone">${ICONES_MENU[i]}</span><span>${esc(aba.titulo)}</span><span class="num">${String(i + 1).padStart(2, "0")}</span>`;
        botao.addEventListener("click", () => {
            mostrarAba(i);
            $("#menuLateral").classList.remove("aberto");
        });
        menu.appendChild(botao);
    });
    $("#botaoMenu").addEventListener("click", () => $("#menuLateral").classList.toggle("aberto"));
}

function mostrarAba(i) {
    document.querySelectorAll("#menu button").forEach((b, k) => b.classList.toggle("ativo", k === i));
    const aba = ABAS[i];
    $("#eyebrow").textContent = aba.eyebrow;
    $("#titulo").textContent = aba.titulo;
    $("#subtitulo").textContent = aba.subtitulo;

    const conteudo = $("#conteudo");
    if (i === 0) {
        montarPainel(conteudo);
        return;
    }
    conteudo.innerHTML = "";
    SECOES[i - 1].blocos.forEach((cfg) => conteudo.appendChild(criarBloco(cfg)));
}

document.addEventListener("DOMContentLoaded", () => {
    montarMenu();
    mostrarAba(0);
});