"""Hledání v textu bez ohledu na velikost písmen a diakritiku."""

from sqlalchemy import ColumnElement, func, or_


def matches(text: str, *columns) -> ColumnElement[bool]:
    escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = func.unaccent(f"%{escaped}%")
    return or_(*(func.unaccent(column).ilike(pattern) for column in columns))
