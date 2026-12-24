from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.esquemas import LancamentoEntrada, LancamentoSaida, Resumo, TotalCategoria
from app.modelos import Conta, Lancamento, Tipo
from app.rotas.contas import buscar_conta
from app.seguranca import SessaoBD, UsuarioAtual

rotas = APIRouter(tags=["Lançamentos"])


def buscar_lancamento(lancamento_id: int, usuario: UsuarioAtual, sessao: SessaoBD) -> Lancamento:
    lancamento = sessao.scalar(
        select(Lancamento)
        .join(Conta, Conta.id == Lancamento.conta_id)
        .where(Lancamento.id == lancamento_id, Conta.usuario_id == usuario.id)
    )
    if lancamento is None:
        raise HTTPException(404, "Lançamento não encontrado")
    return lancamento


@rotas.post("/lancamentos", response_model=LancamentoSaida, status_code=201)
def criar(dados: LancamentoEntrada, usuario: UsuarioAtual, sessao: SessaoBD):
    buscar_conta(dados.conta_id, usuario, sessao)
    lancamento = Lancamento(**dados.model_dump())
    sessao.add(lancamento)
    sessao.commit()
    return lancamento


@rotas.get("/lancamentos", response_model=list[LancamentoSaida])
def listar(
    usuario: UsuarioAtual,
    sessao: SessaoBD,
    conta_id: int | None = None,
    tipo: Tipo | None = None,
    inicio: date | None = None,
    fim: date | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 50,
    pular: Annotated[int, Query(ge=0)] = 0,
):
    consulta = (
        select(Lancamento)
        .join(Conta, Conta.id == Lancamento.conta_id)
        .where(Conta.usuario_id == usuario.id)
    )
    if conta_id is not None:
        consulta = consulta.where(Lancamento.conta_id == conta_id)
    if tipo is not None:
        consulta = consulta.where(Lancamento.tipo == tipo)
    if inicio is not None:
        consulta = consulta.where(Lancamento.data >= inicio)
    if fim is not None:
        consulta = consulta.where(Lancamento.data <= fim)
    consulta = consulta.order_by(Lancamento.data.desc(), Lancamento.id.desc())
    return sessao.scalars(consulta.limit(limite).offset(pular)).all()


@rotas.put("/lancamentos/{lancamento_id}", response_model=LancamentoSaida)
def alterar(
    lancamento_id: int, dados: LancamentoEntrada, usuario: UsuarioAtual, sessao: SessaoBD
):
    lancamento = buscar_lancamento(lancamento_id, usuario, sessao)
    buscar_conta(dados.conta_id, usuario, sessao)
    for campo, valor in dados.model_dump().items():
        setattr(lancamento, campo, valor)
    sessao.commit()
    return lancamento


@rotas.delete("/lancamentos/{lancamento_id}", status_code=204)
def excluir(lancamento_id: int, usuario: UsuarioAtual, sessao: SessaoBD):
    sessao.delete(buscar_lancamento(lancamento_id, usuario, sessao))
    sessao.commit()


@rotas.get("/resumo", response_model=Resumo, tags=["Resumo"])
def resumo_mensal(
    ano: Annotated[int, Query(ge=1900, le=2999)],
    mes: Annotated[int, Query(ge=1, le=12)],
    usuario: UsuarioAtual,
    sessao: SessaoBD,
):
    inicio = date(ano, mes, 1)
    proximo_mes = date(ano + mes // 12, mes % 12 + 1, 1)
    total = func.sum(Lancamento.valor).label("total")
    linhas = sessao.execute(
        select(Lancamento.tipo, Lancamento.categoria, total)
        .join(Conta, Conta.id == Lancamento.conta_id)
        .where(
            Conta.usuario_id == usuario.id,
            Lancamento.data >= inicio,
            Lancamento.data < proximo_mes,
        )
        .group_by(Lancamento.tipo, Lancamento.categoria)
        .order_by(total.desc(), Lancamento.categoria)
    ).all()

    zero = Decimal("0.00")
    receitas = sum((linha.total for linha in linhas if linha.tipo == Tipo.receita), zero)
    despesas = sum((linha.total for linha in linhas if linha.tipo == Tipo.despesa), zero)
    return Resumo(
        ano=ano,
        mes=mes,
        receitas=receitas,
        despesas=despesas,
        saldo=receitas - despesas,
        categorias=[
            TotalCategoria(tipo=linha.tipo, categoria=linha.categoria, total=linha.total)
            for linha in linhas
        ],
    )
