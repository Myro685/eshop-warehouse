"""Připojení k databázi."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)

# expire_on_commit=False: objekty jdou číst i po commitu, bez dalšího dotazu do databáze
SessionFactory = sessionmaker(engine, expire_on_commit=False)
