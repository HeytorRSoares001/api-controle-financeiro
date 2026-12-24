from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import config


def criar_conta(cliente, auth, nome="Corrente"):
    return cliente.post("/contas", json={"nome": nome}, headers=auth).json()["id"]


def lancar(cliente, auth, conta_id, **campos):
    dados = {
        "conta_id": conta_id,
        "tipo": "despesa",
        "categoria": "mercado",
        "valor": "10.00",
        "data": "2026-12-10",
    } | campos
    return cliente.post("/lancamentos", json=dados, headers=auth)


def test_cadastro_nao_devolve_senha_e_recusa_email_repetido(cliente):
    dados = {"nome": "Ana", "email": "ana@example.com", "senha": "senha-de-teste"}
    resposta = cliente.post("/usuarios", json=dados)
    assert resposta.status_code == 201
    assert set(resposta.json()) == {"id", "nome", "email"}
    dados["email"] = "ANA@example.com"
    assert cliente.post("/usuarios", json=dados).status_code == 409


def test_login_com_senha_errada(cliente, entrar):
    entrar()
    dados = {"username": "ana@example.com", "password": "outra-senha"}
    assert cliente.post("/login", data=dados).status_code == 401


def test_rotas_exigem_token_valido(cliente, entrar):
    entrar()
    assert cliente.get("/contas").status_code == 401
    ontem = datetime.now(timezone.utc) - timedelta(days=1)
    vencido = jwt.encode({"sub": "1", "exp": ontem}, config.chave_secreta, "HS256")
    auth = {"Authorization": f"Bearer {vencido}"}
    assert cliente.get("/contas", headers=auth).status_code == 401


def test_saldo_da_conta(cliente, entrar):
    auth = entrar()
    conta = criar_conta(cliente, auth)
    criar_conta(cliente, auth, "Poupança")
    lancar(cliente, auth, conta, tipo="receita", valor="100.00")
    lancar(cliente, auth, conta, valor="0.10")
    lancar(cliente, auth, conta, valor="0.20")
    saldos = {c["nome"]: c["saldo"] for c in cliente.get("/contas", headers=auth).json()}
    assert saldos == {"Corrente": "99.70", "Poupança": "0.00"}


def test_conta_repetida_e_conta_com_lancamentos(cliente, entrar):
    auth = entrar()
    conta = criar_conta(cliente, auth)
    assert cliente.post("/contas", json={"nome": "Corrente"}, headers=auth).status_code == 409
    lancamento = lancar(cliente, auth, conta).json()["id"]
    assert cliente.delete(f"/contas/{conta}", headers=auth).status_code == 409
    assert cliente.delete(f"/lancamentos/{lancamento}", headers=auth).status_code == 204
    assert cliente.delete(f"/contas/{conta}", headers=auth).status_code == 204


@pytest.mark.parametrize("valor", ["0", "-5", "1.999"])
def test_valor_invalido(cliente, entrar, valor):
    auth = entrar()
    conta = criar_conta(cliente, auth)
    assert lancar(cliente, auth, conta, valor=valor).status_code == 422


def test_alterar_e_filtrar_lancamentos(cliente, entrar):
    auth = entrar()
    conta = criar_conta(cliente, auth)
    antigo = lancar(cliente, auth, conta, data="2026-11-30").json()
    novo = lancar(cliente, auth, conta, tipo="receita").json()

    antigo["valor"] = "55.50"
    resposta = cliente.put(f"/lancamentos/{antigo['id']}", json=antigo, headers=auth)
    assert resposta.json()["valor"] == "55.50"

    def ids(**filtros):
        lista = cliente.get("/lancamentos", params=filtros, headers=auth).json()
        return [item["id"] for item in lista]

    assert ids() == [novo["id"], antigo["id"]]
    assert ids(tipo="receita") == [novo["id"]]
    assert ids(inicio="2026-12-01") == [novo["id"]]
    assert ids(fim="2026-11-30") == [antigo["id"]]
    assert ids(limite=1, pular=1) == [antigo["id"]]


def test_uma_pessoa_nao_acessa_dados_de_outra(cliente, entrar):
    ana, bia = entrar("ana@example.com"), entrar("bia@example.com")
    conta_ana, conta_bia = criar_conta(cliente, ana), criar_conta(cliente, bia)
    lancamento = lancar(cliente, ana, conta_ana).json()
    url = f"/lancamentos/{lancamento['id']}"

    assert cliente.get("/lancamentos", headers=bia).json() == []
    assert lancar(cliente, bia, conta_ana).status_code == 404
    assert cliente.put(url, json=lancamento | {"conta_id": conta_bia}, headers=bia).status_code == 404
    assert cliente.put(url, json=lancamento | {"conta_id": conta_bia}, headers=ana).status_code == 404
    assert cliente.delete(url, headers=bia).status_code == 404
    assert cliente.delete(f"/contas/{conta_ana}", headers=bia).status_code == 404


def test_resumo_de_dezembro(cliente, entrar):
    auth, outra = entrar(), entrar("bia@example.com")
    conta = criar_conta(cliente, auth)
    lancar(cliente, auth, conta, tipo="receita", categoria="bolsa", valor="2600.00", data="2026-12-01")
    lancar(cliente, auth, conta, categoria="Mercado", valor="150.25", data="2026-12-31")
    lancar(cliente, auth, conta, categoria="mercado ", valor="49.75")
    lancar(cliente, auth, conta, valor="999.00", data="2026-11-30")
    lancar(cliente, auth, conta, valor="999.00", data="2027-01-01")
    lancar(cliente, outra, criar_conta(cliente, outra), valor="999.00")

    resumo = cliente.get("/resumo", params={"ano": 2026, "mes": 12}, headers=auth).json()
    assert resumo == {
        "ano": 2026,
        "mes": 12,
        "receitas": "2600.00",
        "despesas": "200.00",
        "saldo": "2400.00",
        "categorias": [
            {"tipo": "receita", "categoria": "bolsa", "total": "2600.00"},
            {"tipo": "despesa", "categoria": "mercado", "total": "200.00"},
        ],
    }


def test_resumo_de_mes_vazio(cliente, entrar):
    resumo = cliente.get("/resumo", params={"ano": 2026, "mes": 1}, headers=entrar()).json()
    assert resumo["saldo"] == "0.00"
    assert resumo["categorias"] == []
