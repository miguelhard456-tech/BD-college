# Guia da Interface — Os Camp dos Guri e o Banco de Dados

Este documento explica, aba por aba e botão por botão, o que cada parte da interface do sistema **Os Camp dos Guri** (campeonatos Pokémon) faz no banco de dados PostgreSQL, sem precisar ler código ou comandos SQL.

A ideia é servir de guia rápido para entender, usar e explicar para outras pessoas onde estão os cadastros, onde a normalização foi aplicada e quais recursos de banco de dados funcionam por trás de cada botão.

Para abrir a interface: rode `python api.py` na pasta do projeto e abra `http://localhost:5000`.

---

## Mapa Rápido para Apresentação

Se você quiser mostrar um conceito de banco de dados usando a interface, vá direto para:

| Conceito de Banco de Dados | Onde mostrar na interface |
| --- | --- |
| **Cadastro simples (CRUD: inserir, ler, atualizar, apagar)** | **Participantes** → Cadastrar participante; **Usuários** → Cadastrar usuário; **Campeonatos** → Criar campeonato |
| **Normalização 3FN (tipo sem repetição)** | **Telefones e tipos** → Tipos de usuário e Tipos de disputa; **Usuários** e **Campeonatos** (usam os tipos por chave) |
| **Normalização 4FN (vários valores por pessoa)** | **Telefones e tipos** → Adicionar telefone e Telefones de um participante |
| **Chave estrangeira e integridade referencial** | **Participantes** → Remover participante (com inscrição, o banco bloqueia) |
| **Chave única (UNIQUE)** | **Participantes** → Cadastrar participante com nickname repetido; **Telefones e tipos** → Adicionar telefone repetido |
| **Regra de valor (CHECK)** | **Partidas** → Registrar resultado com placar negativo (a procedure recusa) |
| **Domínio (CREATE DOMAIN)** | **Campeonatos** → Atualizar status (só três valores são aceitos); **Estrutura do banco** → Domínio |
| **Trigger (gatilho automático)** | **Inscrições** → Inscrever num campeonato cheio (recusa); **Log do trigger** (ou aba Log) |
| **Procedure (CALL)** | **Campeonatos** → Finalizar campeonato; **Partidas** → Registrar resultado |
| **Function (FUNCTION)** | **Relatórios** e **Campeonatos** → Total de inscritos e Categoria do campeonato |
| **View** | **Partidas** → Partidas detalhadas; **Painel** → Campeonatos ativos |
| **Operações de conjuntos (UNION, INTERSECT, EXCEPT)** | **Consultas avançadas** → Nomes de todos; **Inscrições** → Estão nos dois e Só no primeiro |
| **Subconsultas (IN, SOME, ALL, EXISTS, NOT EXISTS)** | **Consultas avançadas** e **Usuários** |
| **JOINs (INNER, LEFT, RIGHT, FULL, NATURAL e em cadeia)** | **Campeonatos**, **Participantes**, **Consultas avançadas**, **Inscrições**, **Partidas** |
| **Agregações e GROUP BY / HAVING** | **Relatórios** (todas as abas) |
| **Índices (CREATE INDEX)** | **Estrutura do banco** → Índices |
| **Papéis e permissões (CREATE ROLE, GRANT, REVOKE)** | **Estrutura do banco** → Papel organizador e Permissões |
| **Estrutura do banco (tabelas, chaves, restrições)** | **Estrutura do banco** e **Tabelas** |

---

## 1. Painel (início)

A tela inicial mostra um resumo geral dos campeonatos. Não tem botões de cadastro: tudo é consulta.

- **Banner (faixa de fotos no topo):** mostra o título "Os campeonatos da liga em um só painel" e dois botões.
  - **Ver campeonatos:** abre a aba Campeonatos.
  - **Abrir relatórios:** abre a aba Relatórios.
- **Cartões de resumo (4):** `Total de campeonatos`, `Média de vagas`, `Maior nº de vagas` e `Menor nº de vagas`.
  - **O que faz no banco:** uma consulta de **agregação** (COUNT, AVG, MAX e MIN) sobre a tabela `campeonatos`.
- **Gráfico `Campeonatos por status`:** conta quantos campeonatos existem em cada status.
  - **O que faz no banco:** **GROUP BY** sobre o campo `status` e **COUNT** por grupo.
- **Lista `Campeonatos ativos`:** todos os campeonatos com o nome, a modalidade, as vagas e o status.
  - **O que faz no banco:** **INNER JOIN** entre `campeonatos` e `modalidades`.
- **Card `Em andamento agora`:** mostra o primeiro campeonato em andamento.
  - **O que faz no banco:** lê a **view** `campeonatos_ativos`, que já tem o filtro salvo no banco.
- **Rodapé:** lista as consultas de origem dos dados.

---

## 2. Campeonatos

Gerencia os torneios. Vários botões mostram funções e procedures do banco.

### 2.1 Filtrar campeonatos
- **Campos:** status (opcional) e mínimo de vagas.
- **Botão `Executar`:** lista os campeonatos com vagas acima do mínimo, e do status escolhido, se houver.
- **O que faz no banco:** **WHERE com AND**. Se o status não for escolhido, a condição de status não entra no SQL.

### 2.2 Faixa de vagas
- **Campos:** mínimo e máximo de vagas.
- **Botão `Executar`:** lista os campeonatos com vagas dentro do intervalo, incluindo os extremos.
- **O que faz no banco:** **BETWEEN**.

### 2.3 Criador e modalidade
- **Botão automático (sem campos):** mostra cada campeonato com o nome do criador e o tipo de disputa.
- **O que faz no banco:** **INNER JOIN** com `usuarios` e `modalidades`, e JOIN com `tipos_disputa` por meio da modalidade.

### 2.4 Criar campeonato
- **Campos:** nome, criador, modalidade e máximo de participantes.
- **Botão `Criar campeonato`:** grava o campeonato com status `inscricoes` e a data de hoje.
- **O que faz no banco:** **INSERT**. O banco confere as chaves estrangeiras (criador e modalidade existem?) e o **CHECK** (vagas maiores que zero).

### 2.5 Atualizar status
- **Campos:** campeonato e novo status (só `inscricoes`, `em_progresso` ou `finalizado`).
- **Botão `Atualizar`:** muda o status.
- **O que faz no banco:** **UPDATE**. O **domínio** `dominio_status` recusa qualquer valor que não esteja na lista.

### 2.6 Finalizar campeonato
- **Campo:** campeonato.
- **Botão `Finalizar` (vermelho, ação de perigo):** muda o status para `finalizado`.
- **O que faz no banco:** chama a **procedure** `finalizar_campeonato` (CALL). O **trigger** `trg_log_campeonatos` grava a alteração na tabela de log.

### 2.7 Categoria do campeonato
- **Campo:** campeonato.
- **Botão `Ver categoria`:** mostra Grande (50 ou mais vagas), Médio (20 a 49) ou Pequeno (menos de 20).
- **O que faz no banco:** chama a **function** `categoria_campeonato`, que usa IF e ELSIF dentro do próprio banco.

### 2.8 Total de inscritos
- **Campo:** campeonato.
- **Botão `Contar`:** mostra quantas pessoas estão inscritas.
- **O que faz no banco:** chama a **function** `total_inscritos` (SQL simples com COUNT).

---

## 3. Participantes

Cadastra e gerencia os jogadores.

### 3.1 Lista de participantes
- **Botão automático:** mostra todos os jogadores em ordem alfabética, com o avatar de cada um.
- **O que faz no banco:** **SELECT com ORDER BY**.

### 3.2 Buscar por apelido
- **Campo:** padrão (exemplo: `Lucas%`).
- **Botão `Buscar`:** mostra os jogadores cujo apelido combina com o padrão. `%` significa qualquer sequência de letras, e `_` significa uma letra.
- **O que faz no banco:** **LIKE**.

### 3.3 Cadastrar participante
- **Campos:** nome, nickname e email.
- **Botão `Cadastrar participante`:** grava o jogador.
- **O que faz no banco:** **INSERT**. Nickname e email são **UNIQUE**: se já existir um igual, o banco recusa e a tela mostra a mensagem do banco (`duplicate key value violates unique constraint`). Use `LucasTrainer` para testar.

### 3.4 Participantes sem inscrição
- **Botão automático:** mostra todos os jogadores, inclusive os que não estão em nenhum campeonato.
- **O que faz no banco:** **RIGHT JOIN** com `inscricoes`. Quem não tem inscrição aparece com a posição vazia.

### 3.5 Atualizar nome
- **Campos:** participante e novo nome.
- **Botão `Atualizar`:** muda o nome do jogador.
- **O que faz no banco:** **UPDATE**.

### 3.6 Remover participante (ação de perigo)
- **Campo:** participante.
- **Botão `Remover`:** apaga o jogador.
- **O que faz no banco:** **DELETE**. Se o jogador tiver inscrição, a **chave estrangeira** bloqueia a exclusão para proteger o histórico. A tela mostra o erro do banco.

---

## 4. Inscrições

Mostra quem está em cada campeonato.

### 4.1 Inscrições detalhadas
- **Botão automático:** lista cada inscrição com os dados do jogador.
- **O que faz no banco:** **NATURAL JOIN** com `participantes`, que junta sozinho pela coluna de mesmo nome (`id_participante`).

### 4.2 Inscrever participante
- **Campos:** campeonato, participante e seed (posição de largada).
- **Botão `Inscrever`:** cria a inscrição com status `pendente`.
- **O que faz no banco:** **INSERT**. O banco pode recusar de duas formas:
  - **UNIQUE:** o jogador já está inscrito neste campeonato.
  - **Trigger `trg_limite_vagas`:** o campeonato está cheio. A tela mostra `Campeonato X sem vagas`. Este é o exemplo de regra que o PostgreSQL não tinha como `CREATE ASSERTION`, e foi feita com trigger.

### 4.3 Confirmar inscrição
- **Campo:** inscrição.
- **Botão `Confirmar`:** muda o status para `confirmada`.
- **O que faz no banco:** **UPDATE**.

### 4.4 Remover inscrição (ação de perigo)
- **Campo:** inscrição.
- **Botão `Remover`:** apaga a inscrição.
- **O que faz no banco:** **DELETE**. O papel `organizador` não pode apagar inscrições (**REVOKE**), mas a API se conecta como `postgres`, que tem todas as permissões. Por isso o botão funciona na interface. Isso está explicado na aba Estrutura do banco.

### 4.5 Inscritos de um campeonato
- **Campo:** campeonato.
- **Botão `Listar`:** mostra o apelido, a posição de largada e a situação de cada inscrito, em ordem de posição.
- **O que faz no banco:** chama a **function** `listar_inscritos`, que devolve uma tabela.

### 4.6 Estão nos dois campeonatos
- **Campos:** campeonato A e campeonato B.
- **Botão `Comparar`:** mostra os jogadores que estão nos dois.
- **O que faz no banco:** **INTERSECT** dentro de subconsulta com IN.

### 4.7 Só no primeiro campeonato
- **Campos:** campeonato A e campeonato B.
- **Botão `Comparar`:** mostra os jogadores que estão no A e não estão no B.
- **O que faz no banco:** **EXCEPT**.

---

## 5. Partidas

Mostra os jogos e os resultados.

### 5.1 Campeonato de cada partida
- **Botão automático:** mostra de qual campeonato, fase e rodada cada partida é.
- **O que faz no banco:** **JOIN em cadeia** entre quatro tabelas: `partidas` → `rodadas` → `fases` → `campeonatos`. A partida não guarda o campeonato diretamente: ele é descoberto pela cadeia. Isso é a normalização aplicada.

### 5.2 Partidas detalhadas
- **Botão automático:** mostra a mesma informação do item anterior.
- **O que faz no banco:** lê a **view** `partidas_detalhadas`, que já tem o JOIN salvo.

### 5.3 Registrar resultado (ação de perigo)
- **Campos:** partida, placar do lado 1, placar do lado 2 e vencedor.
- **Botão `Registrar`:** grava o resultado e marca a partida como finalizada.
- **O que faz no banco:** chama a **procedure** `registrar_resultado`. Ela recusa placar negativo com a mensagem `Placar não pode ser negativo` (**RAISE EXCEPTION**). Se der certo, grava o resultado e atualiza o status da partida.

### 5.4 Resultados sem observação
- **Botão automático:** lista os resultados em que o campo de observação está vazio.
- **O que faz no banco:** **IS NULL**. Vazio (NULL) é diferente de texto vazio.

---

## 6. Usuários

Mostra quem organiza os campeonatos.

### 6.1 Lista de usuários
- **Botão automático:** lista os usuários, com o tipo e se estão ativos (Sim/Não).
- **O que faz no banco:** **JOIN** com `tipos_usuario`. O tipo aparece por meio da chave, sem texto repetido (3FN).

### 6.2 Cadastrar usuário
- **Campos:** nome, email e tipo (`criador` ou `admin`).
- **Botão `Cadastrar`:** grava o usuário.
- **O que faz no banco:** **INSERT** com uma **subconsulta**: o tipo escrito vira o id da tabela `tipos_usuario`. Se o tipo não existir, o banco recusa (a coluna do tipo é obrigatória). O email não pode repetir (UNIQUE).

### 6.3 Quem criou campeonato
- **Botão automático:** mostra os usuários que criaram pelo menos um campeonato.
- **O que faz no banco:** **EXISTS**.

### 6.4 Quem não criou campeonato
- **Botão automático:** mostra os usuários que não criaram nenhum campeonato.
- **O que faz no banco:** **NOT EXISTS**.

### 6.5 Modalidades
- **Botão automático:** lista os tipos de campeonato (VGC, Casual, Torneio Rápido) com o tipo de disputa.
- **O que faz no banco:** **JOIN** com `tipos_disputa`.

---

## 7. Relatórios

Análises em forma de tabela e gráfico.

### 7.1 Resumo geral
- **Botão automático:** mostra total de campeonatos, soma de vagas, média, menor e maior.
- **O que faz no banco:** **COUNT, SUM, AVG, MIN e MAX** em uma consulta.

### 7.2 Campeonatos por status
- **Botão automático:** gráfico de barras com a quantidade em cada status.
- **O que faz no banco:** **GROUP BY** com COUNT.

### 7.3 Campeonatos com muitos inscritos
- **Campo:** mínimo de inscritos.
- **Botão `Filtrar`:** mostra os campeonatos com pelo menos esse número de inscritos.
- **O que faz no banco:** **HAVING**, que filtra os grupos depois do GROUP BY.

### 7.4 Inscritos por campeonato
- **Botão automático:** gráfico de barras com o número de inscritos de cada campeonato, inclusive zero.
- **O que faz no banco:** **LEFT JOIN** com GROUP BY e COUNT.

### 7.5 Inscrições por mês
- **Botão automático:** gráfico com o número de inscrições em cada mês.
- **O que faz no banco:** **TO_CHAR** (transforma a data em ano-mês) com GROUP BY.

### 7.6 Vagas restantes
- **Botão automático:** barra de progresso mostrando quanto de cada campeonato está ocupado.
- **O que faz no banco:** a conta (vagas menos inscritos) é feita no próprio banco, com JOIN e GROUP BY.

---

## 8. Consultas avançadas

Consultas com recursos mais complexos.

### 8.1 Campeonatos com fases
- **Botão automático:** mostra todos os campeonatos e todas as fases, inclusive as que não têm correspondência.
- **O que faz no banco:** **FULL OUTER JOIN**.

### 8.2 Nomes de todos
- **Botão automático:** nomes de usuários e participantes juntos, sem repetir.
- **O que faz no banco:** **UNION**.

### 8.3 Participantes com inscrição pendente
- **Botão automático:** jogadores com alguma inscrição ainda não confirmada.
- **O que faz no banco:** **IN** com subconsulta.

### 8.4 Participantes de um campeonato
- **Campo:** campeonato.
- **Botão `Buscar`:** lista os jogadores inscritos no campeonato escolhido.
- **O que faz no banco:** **SOME** (igual a pelo menos um valor da lista).

### 8.5 Maiores que os finalizados
- **Botão automático:** campeonatos com mais vagas que todos os finalizados.
- **O que faz no banco:** **ALL** (maior que todos os valores da subconsulta).

### 8.6 Status distintos
- **Botão automático:** cada status aparece uma vez.
- **O que faz no banco:** **DISTINCT**.

---

## 9. Telefones e tipos

Mostra a normalização de telefones (4FN) e dos tipos (3FN).

### 9.1 Telefones de um participante
- **Campo:** participante.
- **Botão `Ver telefones`:** lista os telefones do jogador, com o id de cada um.
- **O que faz no banco:** **SELECT com WHERE** na tabela `participante_telefone`. Um participante pode ter vários telefones, cada um em uma linha (4FN).

### 9.2 Adicionar telefone
- **Campos:** participante, telefone e tipo (celular, residencial ou comercial).
- **Botão `Adicionar`:** grava o telefone.
- **O que faz no banco:** **INSERT**. O **CHECK** só aceita os três tipos. Se o mesmo telefone já existir para o mesmo participante, o **UNIQUE** recusa. Tente adicionar duas vezes para ver a mensagem.

### 9.3 Remover telefone (ação de perigo)
- **Campo:** id do telefone (aparece no bloco Telefones de um participante).
- **Botão `Remover`:** apaga o telefone.
- **O que faz no banco:** **DELETE** pela chave.

### 9.4 Tipos de usuário (3FN)
- **Botão automático:** lista os tipos (`criador` e `admin`).
- **O que faz no banco:** SELECT da tabela `tipos_usuario`. É ela que os usuários apontam por chave estrangeira.

### 9.5 Tipos de disputa (3FN)
- **Botão automático:** lista os tipos (`competitivo` e `casual`).
- **O que faz no banco:** SELECT da tabela `tipos_disputa`. É ela que as modalidades apontam por chave estrangeira.

---

## 10. Estrutura do banco (somente leitura)

Mostra o que existe no banco, sem alterar nada. Serve para mostrar na apresentação os comandos de estrutura (CREATE, GRANT e REVOKE) que não ficam como botões.

### 10.1 Tabelas do banco
- **Botão automático:** lista as 13 tabelas do schema `public`.
- **O que faz no banco:** consulta o catálogo do PostgreSQL (`information_schema`).

### 10.2 Índices
- **Botão automático:** mostra os índices criados com CREATE INDEX (`idx_inscricoes_campeonato`, `idx_partidas_rodada`) e os criados automaticamente pelas chaves.
- **O que faz no banco:** consulta `pg_indexes`.

### 10.3 Restrições
- **Botão automático:** mostra as chaves primárias, estrangeiras, UNIQUE e CHECK de cada tabela.
- **O que faz no banco:** consulta as restrições do catálogo. Os NOT NULL não aparecem, para não poluir a lista.

### 10.4 Domínio
- **Botão automático:** mostra o domínio `dominio_status`, criado com CREATE DOMAIN.
- **O que faz no banco:** consulta `information_schema.domains`.

### 10.5 Papel organizador
- **Botão automático:** mostra o papel criado com CREATE ROLE. `rolcanlogin` falso quer dizer que ele é NOLOGIN: não entra no banco sozinho, só recebe permissões.
- **O que faz no banco:** consulta `pg_roles`.

### 10.6 Permissões do organizador
- **Botão automático:** mostra quais tabelas e quais operações o papel tem. Por exemplo, SELECT em campeonatos e participantes; SELECT e INSERT em inscrições. O DELETE em inscrições aparece revogado.
- **O que faz no banco:** consulta `role_table_grants`, onde GRANT e REVOKE aparecem.

---

## 11. Tabelas

Permite ver os dados de qualquer tabela do banco.

### 11.1 Visualizar tabela
- **Campo:** tabela (lista com as 13 tabelas).
- **Botão `Mostrar`:** mostra até 100 linhas da tabela escolhida.
- **O que faz no banco:** **SELECT** com LIMIT. A lista de tabelas é fixa na API: outra tabela (como `pg_shadow`) é recusada com a mensagem `não está na lista permitida`. Isso impede a leitura de tabelas do sistema.

---

## 12. Log do trigger

### 12.1 Histórico de alterações
- **Botão automático:** mostra a linha do tempo de cada inserção, alteração ou remoção de campeonato.
- **O que faz no banco:** lê a tabela `log_alteracoes`, que é preenchida pelo **trigger** `trg_log_campeonatos`. Ninguém escreve nela diretamente.

---

## Ações de perigo (botões vermelhos)

Estes botões alteram ou apagam dados no banco. Antes de usar na apresentação, confira o efeito:

| Botão | Aba | O que acontece |
| --- | --- | --- |
| Finalizar | Campeonatos | Muda o status para finalizado e grava no log |
| Remover | Participantes | Apaga o jogador (bloqueado se tiver inscrição) |
| Remover | Inscrições | Apaga a inscrição |
| Registrar | Partidas | Grava o resultado (placar negativo é recusado) |
| Remover | Telefones e tipos | Apaga o telefone |

---

## Conceitos que aparecem nos botões

| Termo | Explicação curta |
| --- | --- |
| **Chave primária** | Identificador único de cada linha da tabela. |
| **Chave estrangeira** | Coluna que aponta para a chave de outra tabela. O banco não aceita um valor que não exista lá. |
| **UNIQUE** | Valor que não pode se repetir na tabela. |
| **CHECK** | Regra que o valor precisa cumprir (por exemplo, vagas maiores que zero). |
| **Domínio** | Tipo personalizado com regra (o status só aceita três valores). |
| **Normalização** | Organizar as tabelas para que cada informação fique em um só lugar. |
| **Trigger** | Ação que o banco executa sozinha quando uma tabela muda. |
| **Procedure** | Ação que o banco executa com CALL. Não devolve valor. |
| **Function** | Trecho de código do banco que devolve um valor (ou uma tabela). Pode ser usada dentro de um SELECT. |
| **View** | Consulta salva no banco, que se comporta como uma tabela. |
| **Índice** | Estrutura que deixa a busca mais rápida, como o índice remissivo de um livro. |
| **Papel e permissão** | Grupo de permissões (GRANT e REVOKE) que define o que cada conexão pode fazer. |
