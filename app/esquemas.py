from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.modelos import Tipo

Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Categoria = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=60)
]


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UsuarioEntrada(BaseModel):
    nome: Nome
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)


class UsuarioSaida(Saida):
    id: int
    nome: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ContaEntrada(BaseModel):
    nome: Nome


class ContaSaida(Saida):
    id: int
    nome: str
    saldo: Decimal


class LancamentoEntrada(BaseModel):
    conta_id: int
    tipo: Tipo
    categoria: Categoria
    descricao: str = Field(default="", max_length=200)
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    data: date


class LancamentoSaida(Saida):
    id: int
    conta_id: int
    tipo: Tipo
    categoria: str
    descricao: str
    valor: Decimal
    data: date


class TotalCategoria(BaseModel):
    tipo: Tipo
    categoria: str
    total: Decimal


class Resumo(BaseModel):
    ano: int
    mes: int
    receitas: Decimal
    despesas: Decimal
    saldo: Decimal
    categorias: list[TotalCategoria]
