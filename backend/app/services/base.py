"""Společný základ služeb: databázová transakce a hodiny."""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.errors import RuleViolationError


class Service:
    def __init__(self, session: Session, clock: Callable[[], datetime]):
        self.session = session
        self.now = clock

    def commit(self) -> None:
        """Potvrdí celý případ užití najednou. Při chybě se neuloží nic."""
        try:
            self.session.commit()
        except IntegrityError as error:
            # Poslední pojistka: pravidlo hlídá i databáze (unikátní kód, zásoba >= 0).
            self.session.rollback()
            raise RuleViolationError(
                "Záznam mezitím změnil někdo jiný. Načtěte stránku znovu a zkuste to ještě jednou."
            ) from error
