"""Nastavení aplikace. Všechno se čte z proměnných prostředí, nic tajného není v kódu."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    seed_demo: bool = False


settings = Settings()
