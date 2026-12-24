# API de Controle Financeiro

API REST para registrar contas, receitas e despesas e ver um resumo mensal por categoria.

**Tecnologias:** Python, FastAPI, SQLAlchemy, PostgreSQL ou SQLite, pytest.

## Como rodar (Windows, PowerShell)

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Preencha `CHAVE_SECRETA` no `.env` e inicie:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload
```

A documentação interativa fica em http://127.0.0.1:8000/docs.

O padrão é SQLite, que não exige instalação. Para PostgreSQL, crie um banco `financeiro` e troque a `DATABASE_URL` no `.env`.

## Rotas

| Método | Rota | O que faz |
| --- | --- | --- |
| POST | `/usuarios` | Cadastra uma pessoa |
| POST | `/login` | Devolve o token de acesso |
| GET | `/eu` | Mostra os dados de quem está logado |
| POST, GET | `/contas` | Cria e lista contas, com saldo |
| DELETE | `/contas/{id}` | Exclui uma conta sem lançamentos |
| POST, GET | `/lancamentos` | Cria e lista, com filtros por conta, tipo e data |
| PUT, DELETE | `/lancamentos/{id}` | Altera e exclui |
| GET | `/resumo?ano=2026&mes=12` | Totais do mês por categoria |

## Testes

```powershell
.venv\Scripts\python -m pytest
```

O GitHub Actions roda os mesmos testes em SQLite e em PostgreSQL a cada envio de código. Para usar outro banco nos testes, defina `TESTE_DATABASE_URL` com um banco vazio: **as tabelas dele são apagadas**.

## Decisões

- Dinheiro usa `Decimal` e `Numeric(12, 2)`, nunca `float`.
- Senhas são guardadas com scrypt e sal aleatório.
- Dados de outra pessoa devolvem 404, para não revelar que existem.

## Próximos passos

- Migrações com Alembic
- Limite de tentativas de login
