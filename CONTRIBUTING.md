# 🤝 Como contribuir

Toda ajuda é bem-vinda — principalmente **novos sites de vagas** e **correções quando um site muda**.

1. Abra uma [issue](../../issues/new/choose) contando o problema ou a ideia.
2. Faça um fork, crie uma branch e faça a mudança.
3. Rode os testes:
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   python -m pytest
   ```
4. Abra o pull request preenchendo o modelo.

## Regras da casa

- **Nada pessoal no repositório**: token, chat id, nome, telefone, currículo. O `config.yaml` daqui é só um exemplo.
- **Tudo configurável vai no `config.yaml`** — não deixe regra de uma pessoa fixa no código.
- **Toda regra nova de filtro ganha um teste** em `tests/` com exemplos reais (o que passa e o que não passa).
- Textos para o usuário em **português**.
- Seja gentil com os sites: pausas entre acessos, limite de tempo e só o necessário.

Detalhes técnicos (estrutura, convenções, armadilhas) estão no [CLAUDE.md](CLAUDE.md), que serve tanto para pessoas quanto para assistentes de IA.
