## O que muda

<!-- Uma ou duas frases. Ex.: "Trigger da R1 (exatamente dois jogadores por jogo)". -->

## Como testar

<!-- Ex.: psql -d xadrez -f db/reset.sql && pytest tests/test_r1.py -->

## Checklist

- [ ] `db/reset.sql` roda do zero sem erro
- [ ] Testes passando (`pytest`)
- [ ] Erros de trigger no formato `R<n>: <mensagem em português>`
- [ ] Nenhuma senha ou `DATABASE_URL` real no código
- [ ] Revisão pedida a alguém de outra frente
