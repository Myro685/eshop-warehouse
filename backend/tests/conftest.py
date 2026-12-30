"""Společná příprava testů.

Integrační testy běží proti skutečnému PostgreSQL, adresu berou z TEST_DATABASE_URL.
"""

import os

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://nenastaveno/x_test")
# Testy mažou data, proto se nikdy nesmí připojit k databázi aplikace.
assert TEST_DATABASE_URL.endswith("_test"), "Název testovací databáze musí končit na _test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
