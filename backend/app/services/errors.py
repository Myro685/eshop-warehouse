"""Chyby aplikační logiky. Vrstva API je převádí na odpovědi HTTP."""

from dataclasses import dataclass


class DomainError(Exception):
    """Předek všech chyb, které má vidět uživatel."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """Záznam neexistuje."""


class RuleViolationError(DomainError):
    """Požadavek porušuje obchodní pravidlo."""


@dataclass(frozen=True)
class Shortage:
    """Kolik kusů produktu chybí."""

    product_id: int
    product_name: str
    requested: int
    available: int


class InsufficientStockError(RuleViolationError):
    """Není dost zboží. Nese seznam všech chybějících produktů, ne jen první."""

    def __init__(self, message: str, shortages: list[Shortage]):
        super().__init__(message)
        self.shortages = shortages
