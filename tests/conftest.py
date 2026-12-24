import os

# Definido antes de importar a aplicação: os testes nunca tocam no banco real.
os.environ["CHAVE_SECRETA"] = "chave-usada-somente-nos-testes-automatizados"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.banco import Base, ativar_chaves_estrangeiras, obter_sessao
from app.main import app


# O GitHub Actions define esta variável para repetir os testes no PostgreSQL.
BANCO_DE_TESTE = os.environ.get("TESTE_DATABASE_URL")


def criar_engine():
    if BANCO_DE_TESTE:
        return create_engine(BANCO_DE_TESTE)
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    event.listen(engine, "connect", ativar_chaves_estrangeiras)
    return engine


@pytest.fixture
def cliente():
    engine = criar_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    def sessao_de_teste():
        with Session(engine) as sessao:
            yield sessao

    app.dependency_overrides[obter_sessao] = sessao_de_teste
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def entrar(cliente):
    """Cadastra uma pessoa e devolve o cabeçalho de autenticação dela."""

    def _entrar(email="ana@example.com"):
        senha = "senha-de-teste"
        cliente.post("/usuarios", json={"nome": "Teste", "email": email, "senha": senha})
        resposta = cliente.post("/login", data={"username": email, "password": senha})
        return {"Authorization": f"Bearer {resposta.json()['access_token']}"}

    return _entrar
