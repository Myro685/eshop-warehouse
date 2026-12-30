"""Produkty, kategorie a pohled na zásobu produktu."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from app.db.models import Category, Product, Warehouse
from app.db.repositories.catalog import CatalogRepository
from app.db.repositories.stock import StockRepository
from app.services.base import Service
from app.services.errors import NotFoundError, RuleViolationError
from app.services.rules import StockStatus, stock_status


@dataclass(frozen=True)
class ProductData:
    """Údaje, které o produktu zadává uživatel."""

    code: str
    name: str
    description: str
    purchase_price: Decimal
    sale_price: Decimal
    min_stock: int
    variant_group: str | None
    category_ids: list[int]
    active: bool = True


@dataclass(frozen=True)
class WarehouseQuantity:
    warehouse: Warehouse
    quantity: int


@dataclass(frozen=True)
class ProductOverview:
    """Produkt i s tím, kolik ho kde je."""

    product: Product
    stock: list[WarehouseQuantity]
    on_hand: int
    reserved: int
    available: int
    status: StockStatus


class CatalogService(Service):
    def __init__(self, session, clock):
        super().__init__(session, clock)
        self.catalog = CatalogRepository(session)
        self.stock = StockRepository(session)

    # --- produkty ---

    def list_products(
        self,
        search: str | None = None,
        category_id: int | None = None,
        status: StockStatus | None = None,
        include_inactive: bool = False,
    ) -> list[ProductOverview]:
        products = self.catalog.list_products(
            search=search, category_id=category_id, include_inactive=include_inactive
        )
        overviews = self._with_stock(products)
        return [o for o in overviews if status is None or o.status == status]

    def list_to_reorder(self) -> list[ProductOverview]:
        """Produkty pod minimální zásobou, nejhorší první."""
        overviews = self._with_stock(self.catalog.list_products())
        below = [o for o in overviews if o.available < o.product.min_stock]
        return sorted(below, key=lambda o: o.available - o.product.min_stock)

    def get_product(self, product_id: int) -> ProductOverview:
        return self._with_stock([self._product(product_id)])[0]

    def list_variants(self, product_id: int) -> list[ProductOverview]:
        """Ostatní produkty ze stejné řady (třeba jiné barvy)."""
        product = self._product(product_id)
        if not product.variant_group:
            return []
        siblings = self.catalog.list_products(variant_group=product.variant_group)
        return self._with_stock([p for p in siblings if p.id != product_id])

    def create_product(self, data: ProductData) -> ProductOverview:
        self._ensure_code_is_free(data.code)
        product = Product()
        self._fill(product, data)
        self.catalog.add(product)
        self.commit()
        return self.get_product(product.id)

    def update_product(self, product_id: int, data: ProductData) -> ProductOverview:
        """Změna ceny se projeví jen v nových objednávkách, staré mají vlastní kopii ceny."""
        product = self._product(product_id)
        self._ensure_code_is_free(data.code, except_id=product_id)
        self._fill(product, data)
        self.commit()
        return self.get_product(product_id)

    # --- kategorie ---

    def list_categories(self) -> list[tuple[Category, int]]:
        return self.catalog.list_categories()

    def create_category(self, name: str) -> Category:
        self._ensure_category_name_is_free(name)
        category = Category(name=name)
        self.catalog.add(category)
        self.commit()
        return category

    def rename_category(self, category_id: int, name: str) -> Category:
        category = self._category(category_id)
        self._ensure_category_name_is_free(name, except_id=category_id)
        category.name = name
        self.commit()
        return category

    def delete_category(self, category_id: int) -> None:
        category = self._category(category_id)
        count = self.catalog.count_products_in(category_id)
        if count:
            raise RuleViolationError(
                f"Kategorii {category.name} nejde smazat, počet produktů v ní: {count}. "
                "Nejdřív je přeřaďte jinam."
            )
        self.catalog.delete_category(category)
        self.commit()

    # --- pomocné ---

    def _with_stock(self, products: Iterable[Product]) -> list[ProductOverview]:
        products = list(products)
        ids = [product.id for product in products]
        warehouses = self.stock.list_warehouses()
        quantities = self.stock.quantities(ids)
        totals = self.stock.totals(ids)
        return [
            ProductOverview(
                product=product,
                stock=[
                    WarehouseQuantity(w, quantities.get((product.id, w.id), 0)) for w in warehouses
                ],
                on_hand=totals[product.id].on_hand,
                reserved=totals[product.id].reserved,
                available=totals[product.id].available,
                status=stock_status(totals[product.id].available, product.min_stock),
            )
            for product in products
        ]

    def _fill(self, product: Product, data: ProductData) -> None:
        product.code = data.code
        product.name = data.name
        product.description = data.description
        product.purchase_price = data.purchase_price
        product.sale_price = data.sale_price
        product.min_stock = data.min_stock
        product.variant_group = data.variant_group or None
        product.active = data.active
        product.categories = self._categories(data.category_ids)

    def _categories(self, ids: list[int]) -> list[Category]:
        categories = self.catalog.categories_by_ids(ids)
        if len(categories) != len(set(ids)):
            raise NotFoundError("Některá z vybraných kategorií už neexistuje.")
        return categories

    def _product(self, product_id: int) -> Product:
        product = self.catalog.get_product(product_id)
        if product is None:
            raise NotFoundError("Produkt neexistuje.")
        return product

    def _category(self, category_id: int) -> Category:
        category = self.catalog.get_category(category_id)
        if category is None:
            raise NotFoundError("Kategorie neexistuje.")
        return category

    def _ensure_code_is_free(self, code: str, except_id: int | None = None) -> None:
        existing = self.catalog.product_by_code(code)
        if existing and existing.id != except_id:
            raise RuleViolationError(f"Kód {code} už má produkt {existing.name}.")

    def _ensure_category_name_is_free(self, name: str, except_id: int | None = None) -> None:
        existing = self.catalog.category_by_name(name)
        if existing and existing.id != except_id:
            raise RuleViolationError(f"Kategorie {existing.name} už existuje.")
