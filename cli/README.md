# cli/

Menu no terminal que roda as 5 consultas com os parâmetros X, Y e Z (Frente 1). É o programa que o enunciado pede.

Usa o módulo comum `comum/db.py`, o mesmo da app web. Rode a partir da raiz do repositório:

```bash
export DATABASE_URL=postgresql://xadrez:xadrez@localhost:5432/xadrez
python -m cli.menu        # ou: python cli/menu.py
```

- Opções 1 a 5 rodam as consultas; 0 sai.
- Pede X (país), Y (hotel) e Z (intervalo de datas) só nas consultas que usam cada um. Enter usa o padrão: Brasil para X e "sem filtro" para Y e Z.
- Mostra a chamada SQL feita (ex.: `consulta_5(1, NULL, NULL)`) e o resultado como tabela.
- Se o banco estiver fora do ar, ou se uma consulta ainda não existir, mostra uma mensagem e volta ao menu.
