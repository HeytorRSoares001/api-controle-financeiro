from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.esquemas import Token, UsuarioEntrada, UsuarioSaida
from app.modelos import Usuario
from app.seguranca import SessaoBD, UsuarioAtual, criar_token, gerar_hash, senha_confere

rotas = APIRouter(tags=["Usuários"])


@rotas.post("/usuarios", response_model=UsuarioSaida, status_code=201)
def cadastrar(dados: UsuarioEntrada, sessao: SessaoBD):
    usuario = Usuario(
        nome=dados.nome, email=dados.email.lower(), senha_hash=gerar_hash(dados.senha)
    )
    sessao.add(usuario)
    try:
        sessao.commit()
    except IntegrityError:
        raise HTTPException(409, "E-mail já cadastrado")
    return usuario


@rotas.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], sessao: SessaoBD):
    """O campo `username` recebe o e-mail (nome exigido pelo padrão OAuth2)."""
    usuario = sessao.scalar(select(Usuario).where(Usuario.email == form.username.lower()))
    if usuario is None or not senha_confere(form.password, usuario.senha_hash):
        raise HTTPException(401, "E-mail ou senha incorretos")
    return Token(access_token=criar_token(usuario.id))


@rotas.get("/eu", response_model=UsuarioSaida)
def meus_dados(usuario: UsuarioAtual):
    return usuario
