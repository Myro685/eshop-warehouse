FROM python:3.13-slim AS base
RUN pip install --no-cache-dir uv
ENV UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY . .

# Obraz pro testy: navíc obsahuje pytest a další vývojové nástroje.
FROM base AS test
RUN uv sync --frozen
CMD ["pytest"]

FROM base AS production
RUN useradd --system app
USER app
EXPOSE 8000
# Při startu se nejdřív dorovná schéma databáze, pak případně ukázková data, pak běží API.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
