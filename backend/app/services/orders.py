"""Objednávky: přijetí, změna, platba, expedice a zrušení.

Kdy se co děje se zásobou:
- přijetí objednávky zboží rezervuje (počítá se z otevřených objednávek, nikam se neukládá)
- expedice ho fyzicky odečte ze skladu a zapíše pohyby
- zrušení rezervaci uvolní
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.db.models import (
    OPEN_STATUSES,
    Order,
    OrderEvent,
    OrderEventType,
    OrderItem,
    OrderStatus,
    Product,
    Warehouse,
)
from app.db.repositories.catalog import CatalogRepository
from app.db.repositories.customers import CustomerRepository
from app.db.repositories.orders import OrderRepository
from app.db.repositories.stock import StockRepository
from app.services.base import Service
from app.services.errors import (
    InsufficientStockError,
    NotFoundError,
    RuleViolationError,
    Shortage,
)
from app.services.rules import (
    Pick,
    format_czk,
    missing_quantities,
    picks_match_order,
    plan_picking,
)
from app.services.stock import StockService


@dataclass(frozen=True)
class OrderLine:
    product_id: int
    quantity: int
    # Prázdná cena = u nové položky aktuální ceník, u stávající zůstává původní cena.
    unit_price: Decimal | None = None


@dataclass(frozen=True)
class PickingPlan:
    """Návrh výdeje pro obsluhu."""

    picks: list[Pick]
    warehouses: list[Warehouse]
    stock: dict[tuple[int, int], int]  # kolik kusů kde leží, klíč (produkt, sklad)

    @property
    def is_split(self) -> bool:
        """Jde zboží z více skladů, tedy ve více balících?"""
        return len({pick.warehouse_id for pick in self.picks}) > 1


class OrderService(Service):
    def __init__(self, session, clock, stock_service: StockService):
        super().__init__(session, clock)
        self.orders = OrderRepository(session)
        self.catalog = CatalogRepository(session)
        self.customers = CustomerRepository(session)
        self.stock = StockRepository(session)
        self.stock_service = stock_service

    # --- čtení ---

    def list_orders(self, **filters) -> tuple[list[Order], int]:
        return self.orders.list_orders(**filters)

    def get(self, order_id: int) -> Order:
        order = self.orders.get(order_id)
        if order is None:
            raise NotFoundError("Objednávka neexistuje.")
        return order

    # --- změny ---

    def create(self, customer_id: int, lines: Sequence[OrderLine], note: str = "") -> Order:
        """Přijme objednávku a zboží rezervuje. Když zboží není, odmítne ji celou."""
        customer = self.customers.get(customer_id)
        if customer is None:
            raise NotFoundError("Zákazník neexistuje.")
        if not customer.active:
            raise RuleViolationError("Zákazník je neaktivní. Nejdřív ho znovu aktivujte.")

        products = self._lock_ordered_products(lines)
        self._check_availability(lines, products)

        order = Order(customer=customer, status=OrderStatus.NEW, note=note, created_at=self.now())
        order.items = [
            OrderItem(
                product=products[line.product_id],
                quantity=line.quantity,
                unit_price=self._price(line, products[line.product_id]),
            )
            for line in lines
        ]
        self.orders.add(order)
        self._log(order, OrderEventType.CREATED)
        self.commit()
        return order

    def change_items(self, order_id: int, lines: Sequence[OrderLine], reason: str = "") -> Order:
        """Změní položky neodeslané objednávky. Po zaplacení je povinný důvod."""
        order = self._locked(order_id)
        if order.status not in OPEN_STATUSES:
            raise RuleViolationError("Odeslanou ani zrušenou objednávku nejde změnit.")
        if order.status == OrderStatus.PAID and not reason.strip():
            raise RuleViolationError("Objednávka je zaplacená, napište důvod změny.")

        current = {item.product_id: item for item in order.items}
        products = self._lock_ordered_products(lines, already_ordered=set(current))
        self._check_availability(
            lines, products, {product_id: item.quantity for product_id, item in current.items()}
        )

        changes = []
        for line in lines:
            product = products[line.product_id]
            item = current.pop(line.product_id, None)
            if item is None:
                order.items.append(
                    OrderItem(
                        product=product,
                        quantity=line.quantity,
                        unit_price=self._price(line, product),
                    )
                )
                changes.append(f"přidáno {product.name} {line.quantity} ks")
                continue
            if item.quantity != line.quantity:
                changes.append(f"{product.name} {item.quantity} → {line.quantity} ks")
                item.quantity = line.quantity
            if line.unit_price is not None and item.unit_price != line.unit_price:
                changes.append(
                    f"{product.name} cena {format_czk(item.unit_price)} → {format_czk(line.unit_price)}"
                )
                item.unit_price = line.unit_price
        for item in current.values():  # co v novém seznamu chybí, se odebere
            order.items.remove(item)
            changes.append(f"odebráno {item.product.name} {item.quantity} ks")

        if changes:
            text = "; ".join(changes)
            self._log(order, OrderEventType.CHANGED, f"{text}. {reason.strip()}".strip())
        self.commit()
        return order

    def pay(self, order_id: int) -> Order:
        order = self._locked(order_id)
        if order.status != OrderStatus.NEW:
            raise RuleViolationError("Zaplatit jde jen nově přijatou objednávku.")
        order.status = OrderStatus.PAID
        order.paid_amount = order.total
        self._log(order, OrderEventType.PAID, f"Zaplaceno {format_czk(order.total)}")
        self.commit()
        return order

    def settle(self, order_id: int) -> Order:
        """Zaznamená, že doplatek dorazil nebo že se přeplatek vrátil."""
        order = self._locked(order_id)
        balance = order.balance
        if balance == 0:
            raise RuleViolationError("Objednávka je vyrovnaná, není co doplatit ani vrátit.")
        order.paid_amount += balance
        text = (
            f"Doplaceno {format_czk(balance)}" if balance > 0 else f"Vráceno {format_czk(-balance)}"
        )
        self._log(order, OrderEventType.SETTLED, text)
        self.commit()
        return order

    def cancel(self, order_id: int, reason: str = "") -> Order:
        order = self._locked(order_id)
        if order.status not in OPEN_STATUSES:
            raise RuleViolationError("Zrušit jde jen objednávku, která ještě neodešla.")
        order.status = OrderStatus.CANCELLED
        self._log(order, OrderEventType.CANCELLED, reason.strip())
        self.commit()
        return order

    def picking_plan(self, order_id: int) -> PickingPlan:
        """Návrh, ze kterého skladu co vzít."""
        order = self.get(order_id)
        if order.status not in OPEN_STATUSES:
            raise RuleViolationError("Objednávka už nečeká na expedici.")
        requested = self._requested(order)
        warehouses = self.stock.list_warehouses()
        quantities = self.stock.quantities(requested)
        picks = plan_picking(requested, quantities, [w.id for w in warehouses])
        if picks is None:
            raise InsufficientStockError(
                "Zboží na skladě chybí, i když bylo rezervované. Stav nejspíš snížila inventura.",
                [
                    Shortage(item.product_id, item.product.name, item.quantity, on_hand)
                    for item in order.items
                    if (
                        on_hand := sum(
                            quantities.get((item.product_id, w.id), 0) for w in warehouses
                        )
                    )
                    < item.quantity
                ],
            )
        return PickingPlan(picks, warehouses, quantities)

    def ship(self, order_id: int, picks: Sequence[Pick] | None = None) -> Order:
        """Odešle objednávku: odečte zboží ze skladů a zapíše výdeje.

        Bez picks se použije navržený výdej.
        """
        order = self._locked(order_id)
        if order.status != OrderStatus.PAID:
            raise RuleViolationError("Odeslat jde jen zaplacenou objednávku.")
        if order.balance != 0:
            raise RuleViolationError("Nejdřív vyrovnejte doplatek nebo přeplatek.")
        if picks is None:
            picks = self.picking_plan(order_id).picks
        if not picks_match_order(self._requested(order), picks):
            raise RuleViolationError("Vydané počty kusů nesedí s objednávkou.")

        self.stock_service.issue_for_order(order.id, picks)
        order.status = OrderStatus.SHIPPED
        order.shipped_at = self.now()
        names = {w.id: w.name for w in self.stock.list_warehouses()}
        used = sorted({names[pick.warehouse_id] for pick in picks})
        self._log(order, OrderEventType.SHIPPED, f"Vydáno ze skladu: {', '.join(used)}")
        self.commit()
        return order

    # --- pomocné ---

    def _locked(self, order_id: int) -> Order:
        order = self.orders.lock(order_id)
        if order is None:
            raise NotFoundError("Objednávka neexistuje.")
        return order

    def _lock_ordered_products(
        self, lines: Sequence[OrderLine], already_ordered: set[int] = frozenset()
    ) -> dict[int, Product]:
        """Zkontroluje řádky a zamkne produkty, aby je mezitím nevyprodal někdo jiný."""
        if not lines:
            raise RuleViolationError("Objednávka musí mít aspoň jednu položku.")
        if any(line.quantity < 1 for line in lines):
            raise RuleViolationError("Počet kusů musí být aspoň 1.")
        ids = {line.product_id for line in lines}
        if len(ids) != len(lines):
            raise RuleViolationError("Každý produkt zadejte v objednávce jen jednou.")
        products = self.catalog.lock_products(ids)
        if len(products) != len(ids):
            raise NotFoundError("Některý z objednaných produktů neexistuje.")
        for product in products.values():
            if not product.active and product.id not in already_ordered:
                raise RuleViolationError(f"Produkt {product.name} se už neprodává.")
        return products

    def _check_availability(
        self,
        lines: Sequence[OrderLine],
        products: dict[int, Product],
        already_reserved: dict[int, int] | None = None,
    ) -> None:
        """Tady se rozhoduje, jestli se objednávka přijme."""
        requested = {line.product_id: line.quantity for line in lines}
        totals = self.stock.totals(requested)
        available = {product_id: total.available for product_id, total in totals.items()}
        own = already_reserved or {}
        shortages = [
            Shortage(
                product_id=product_id,
                product_name=products[product_id].name,
                requested=requested[product_id],
                available=max(available[product_id] + own.get(product_id, 0), 0),
            )
            for product_id in missing_quantities(requested, available, own)
        ]
        if shortages:
            raise InsufficientStockError("Na objednávku není dost zboží.", shortages)

    @staticmethod
    def _requested(order: Order) -> dict[int, int]:
        return {item.product_id: item.quantity for item in order.items}

    @staticmethod
    def _price(line: OrderLine, product: Product) -> Decimal:
        return product.sale_price if line.unit_price is None else line.unit_price

    def _log(self, order: Order, type: OrderEventType, note: str = "") -> None:
        order.events.append(OrderEvent(type=type, note=note, created_at=self.now()))
