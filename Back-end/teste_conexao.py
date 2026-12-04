"""
teste_conexao.py - Passo 1: confirma que o Python fala com o banco pelo ODBC.

Rode:  python teste_conexao.py
Se tudo estiver certo, aparece a lista de tabelas, os campeonatos e a contagem de participantes.
"""
import sys

import banco as b


def main():
    if not b.SENHA:
        print("ERRO: a senha não foi definida.")
        print("Defina a variável CAMP_SENHA (veja LEIA_ME.md) e rode de novo.")
        sys.exit(1)

    try:
        tabelas = b.consultar(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY table_name"
        )
    except Exception as erro:
        print("ERRO ao conectar:", erro)
        print("Confira CAMP_DRIVER, CAMP_SENHA e se o banco camp_dos_guri existe.")
        sys.exit(1)

    print(f"Conexão OK com o banco '{b.BANCO}'.")
    print(f"Tabelas encontradas ({len(tabelas)}):")
    for linha in tabelas:
        print("  -", linha["table_name"])

    print("\nCampeonatos:")
    for c in b.listar_campeonatos_simples():
        print(f"  {c['id_campeonato']} - {c['nome']}")

    print("\nParticipantes:", len(b.listar_participantes()))
    print("\nTudo certo. Pode seguir para o passo 2 (rodar a api.py).")


if __name__ == "__main__":
    main()
