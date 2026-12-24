from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Lê as configurações do arquivo .env ou das variáveis de ambiente."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    chave_secreta: str = Field(min_length=32)
    database_url: str = "sqlite:///./financeiro.db"
    minutos_token: int = 60


config = Config()
