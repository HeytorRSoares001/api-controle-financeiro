from decimal import Decimal

from fastapi import APIRouter, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError

from app.esquemas import ContaEntrada, ContaSaida
from app.modelos import Conta, Lancamento, Tipo
from app.seguranca import SessaoBD, UsuarioAtual

rotas = APIRouter(prefix="/contas", tags=["Contas"])


def buscar_conta(conta_id: int, usuario: UsuarioAtual, sessao: SessaoBD) -> Conta:
    """Conta de outra pessoa também devolve 404, para não revelar que ela existe."""
    conta = sessao.scalar(
        select(Conta).where(Conta.id == conta_id, Conta.usuario_id == usuario.id)
    )
    if conta is None:
        raise HTTPException(404, "Conta não encontrada")
    return conta


@rotas.post("", response_model=ContaSaida, status_code=201)
def criar(dados: ContaEntrada, usuario: UsuarioAtual, sessao: SessaoBD):
    conta = Conta(usuario_id=usuario.id, nome=dados.nome)
    sessao.add(conta)
    try:
        sessao.commit()
    except IntegrityError:
        raise HTTPException(409, "Você já tem uma conta com esse nome")
    return ContaSaida(id=conta.id, nome=conta.nome, saldo=Decimal("0.00"))


@rotas.get("", response_model=list[ContaSaida])
def listar(usuario: UsuarioAtual, sessao: SessaoBD):
    valor_com_sinal = case(
        (Lancamento.tipo == Tipo.receita, Lancamento.valor), else_=-Lancamento.valor
    )
    consulta = (
        select(Conta.id, Conta.nome, func.sum(valor_com_sinal).label("saldo"))
        .outerjoin(Lancamento, Lancamento.conta_id == Conta.id)
        .where(Conta.usuario_id == usuario.id)
        .group_by(Conta.id, Conta.nome)
        .order_by(Conta.nome)
    )
    return [
        ContaSaida(id=linha.id, nome=linha.nome, saldo=linha.saldo or Decimal("0.00"))
        for linha in sessao.execute(consulta)
    ]


@rotas.delete("/{conta_id}", status_code=204)
def excluir(conta_id: int, usuario: UsuarioAtual, sessao: SessaoBD):
    sessao.delete(buscar_conta(conta_id, usuario, sessao))
    try:
        sessao.commit()
    except IntegrityError:
        raise HTTPException(409, "A conta tem lançamentos; exclua-os antes")
