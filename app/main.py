from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.banco import Base, engine
from app.rotas import contas, lancamentos, usuarios


@asynccontextmanager
async def ao_iniciar(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="API de Controle Financeiro",
    description="Contas, receitas, despesas e resumo mensal por categoria.",
    version="0.1.0",
    lifespan=ao_iniciar,
)
app.include_router(usuarios.rotas)
app.include_router(contas.rotas)
app.include_router(lancamentos.rotas)
