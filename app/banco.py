from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import config

eh_sqlite = config.database_url.startswith("sqlite")

# O FastAPI atende requisições em várias threads, e o SQLite bloqueia isso por padrão.
engine = create_engine(
    config.database_url,
    connect_args={"check_same_thread": False} if eh_sqlite else {},
)
Sessao = sessionmaker(engine)


if eh_sqlite:

    @event.listens_for(engine, "connect")
    def ativar_chaves_estrangeiras(conexao, _):
        conexao.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


def obter_sessao():
    with Sessao() as sessao:
        yield sessao
