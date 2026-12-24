import enum
from datetime import date
from decimal import Decimal

from sqlalchemy import Enum, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.banco import Base


class Tipo(str, enum.Enum):
    receita = "receita"
    despesa = "despesa"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(200))


class Conta(Base):
    __tablename__ = "contas"
    __table_args__ = (UniqueConstraint("usuario_id", "nome"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    nome: Mapped[str] = mapped_column(String(60))


class Lancamento(Base):
    __tablename__ = "lancamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id"), index=True)
    tipo: Mapped[Tipo] = mapped_column(Enum(Tipo))
    categoria: Mapped[str] = mapped_column(String(60))
    descricao: Mapped[str] = mapped_column(String(200), default="")
    # Numeric em vez de float: dinheiro não pode ter erro de arredondamento.
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    data: Mapped[date] = mapped_column(index=True)
