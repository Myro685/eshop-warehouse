"""Hledání bez ohledu na velikost písmen a diakritiku, řazení podle české abecedy."""

from sqlalchemy import ColumnElement, collate, func, or_


def matches(text: str, *columns) -> ColumnElement[bool]:
    escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = func.unaccent(f"%{escaped}%")
    return or_(*(func.unaccent(column).ilike(pattern) for column in columns))


def czech_order(column) -> ColumnElement:
    """Česká abeceda: Káča je před Kroketem a Ch až za H."""
    return collate(column, "cs-x-icu")
