import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.banco import obter_sessao
from app.config import config
from app.modelos import Usuario

ALGORITMO = "HS256"
oauth2 = OAuth2PasswordBearer(tokenUrl="/login")

SessaoBD = Annotated[Session, Depends(obter_sessao)]


def _derivar(senha: str, sal: bytes) -> bytes:
    return hashlib.scrypt(senha.encode(), salt=sal, n=2**14, r=8, p=1)


def gerar_hash(senha: str) -> str:
    """Guarda sal + hash. A senha original nunca vai para o banco."""
    sal = secrets.token_bytes(16)
    return f"{sal.hex()}${_derivar(senha, sal).hex()}"


def senha_confere(senha: str, senha_hash: str) -> bool:
    sal, esperado = senha_hash.split("$")
    return hmac.compare_digest(_derivar(senha, bytes.fromhex(sal)), bytes.fromhex(esperado))


def criar_token(usuario_id: int) -> str:
    expira = datetime.now(timezone.utc) + timedelta(minutes=config.minutos_token)
    return jwt.encode({"sub": str(usuario_id), "exp": expira}, config.chave_secreta, ALGORITMO)


def obter_usuario(token: Annotated[str, Depends(oauth2)], sessao: SessaoBD) -> Usuario:
    erro = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Token inválido ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        dados = jwt.decode(
            token, config.chave_secreta, [ALGORITMO], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError:
        raise erro
    usuario = sessao.get(Usuario, int(dados["sub"]))
    if usuario is None:
        raise erro
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(obter_usuario)]
