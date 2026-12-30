"""Dotazy na produkty a kategorie."""

from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Category, Product, product_category
from app.db.repositories.search import czech_order, matches


class CatalogRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, entity: Product | Category) -> None:
        self.session.add(entity)

    # --- produkty ---

    def get_product(self, product_id: int) -> Product | None:
        return self.session.get(Product, product_id)

    def product_by_code(self, code: str) -> Product | None:
        return self.session.scalar(select(Product).where(func.lower(Product.code) == code.lower()))

    def list_products(
        self,
        search: str | None = None,
        category_id: int | None = None,
        variant_group: str | None = None,
        include_inactive: bool = False,
    ) -> list[Product]:
        query = (
            select(Product)
            .options(selectinload(Product.categories))
            .order_by(czech_order(Product.name))
        )
        if search:
            query = query.where(matches(search, Product.name, Product.code))
        if category_id is not None:
            query = query.where(Product.categories.any(Category.id == category_id))
        if variant_group is not None:
            query = query.where(Product.variant_group == variant_group)
        if not include_inactive:
            query = query.where(Product.active)
        return list(self.session.scalars(query))

    def lock_products(self, product_ids: Iterable[int]) -> dict[int, Product]:
        """Zamkne produkty do konce transakce.

        Druhá objednávka na stejný produkt počká, až první skončí. Zamyká se vždy
        ve stejném pořadí (podle id), aby se dvě objednávky nezablokovaly navzájem.
        """
        query = (
            select(Product)
            .where(Product.id.in_(set(product_ids)))
            .order_by(Product.id)
            .with_for_update()
        )
        return {product.id: product for product in self.session.scalars(query)}

    # --- kategorie ---

    def get_category(self, category_id: int) -> Category | None:
        return self.session.get(Category, category_id)

    def category_by_name(self, name: str) -> Category | None:
        return self.session.scalar(
            select(Category).where(func.lower(Category.name) == name.lower())
        )

    def categories_by_ids(self, ids: Iterable[int]) -> list[Category]:
        return list(self.session.scalars(select(Category).where(Category.id.in_(set(ids)))))

    def list_categories(self) -> list[tuple[Category, int]]:
        """Kategorie s počtem produktů."""
        query = (
            select(Category, func.count(product_category.c.product_id))
            .outerjoin(product_category)
            .group_by(Category.id)
            .order_by(czech_order(Category.name))
        )
        return [(category, count) for category, count in self.session.execute(query)]

    def count_products_in(self, category_id: int) -> int:
        query = select(func.count()).where(product_category.c.category_id == category_id)
        return self.session.scalar(query) or 0

    def delete_category(self, category: Category) -> None:
        self.session.delete(category)
