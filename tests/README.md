# tests/

Testes automáticos (pytest), organizados pela Frente 4. Cada teste recria o banco do zero com `db/reset.sql`.

- `test_consultas.py`: resultado esperado de cada consulta no seed (Frente 2).
- `test_r<n>_*.py`: para cada restrição, um caso que falha com `R<n>: …` e um que passa (Frentes 3 e 4).

O que cada teste precisa cobrir está no "Plano de testes" do Notion.

```bash
pip install -r requirements-dev.txt
DATABASE_URL=postgresql://xadrez:xadrez@localhost:5432/xadrez pytest
```
