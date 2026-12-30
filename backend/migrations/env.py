"""Spouštění migrací. Adresa databáze se bere ze stejného nastavení jako v aplikaci."""

from logging.config import fileConfig

from alembic import context

from app.db.models import Base
from app.db.session import engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
