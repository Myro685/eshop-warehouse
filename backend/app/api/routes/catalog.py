"""Produkty a kategorie."""

from fastapi import APIRouter

from app.api.deps import PathId, QueryId, ServicesDep
from app.api.schemas import CategoryIn, CategoryOut, CategoryWithCount, ProductIn, ProductOut
from app.services.catalog import ProductData
from app.services.types import StockStatus

router = APIRouter(tags=["Produkty a kategorie"])


@router.get("/products", response_model=list[ProductOut], summary="Seznam produktů se zásobou")
def list_products(
    services: ServicesDep,
    search: str | None = None,
    category_id: QueryId = None,
    status: StockStatus | None = None,
    include_inactive: bool = False,
):
    return services.catalog.list_products(search, category_id, status, include_inactive)


@router.get("/products/to-reorder", response_model=list[ProductOut], summary="Co doobjednat")
def list_to_reorder(services: ServicesDep):
    return services.catalog.list_to_reorder()


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductIn, services: ServicesDep):
    return services.catalog.create_product(ProductData(**data.model_dump()))


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: PathId, services: ServicesDep):
    return services.catalog.get_product(product_id)


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: PathId, data: ProductIn, services: ServicesDep):
    return services.catalog.update_product(product_id, ProductData(**data.model_dump()))


@router.get("/products/{product_id}/variants", response_model=list[ProductOut])
def list_variants(product_id: PathId, services: ServicesDep):
    return services.catalog.list_variants(product_id)


@router.get("/categories", response_model=list[CategoryWithCount])
def list_categories(services: ServicesDep):
    return [
        CategoryWithCount(id=category.id, name=category.name, product_count=count)
        for category, count in services.catalog.list_categories()
    ]


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, services: ServicesDep):
    return services.catalog.create_category(data.name)


@router.put("/categories/{category_id}", response_model=CategoryOut)
def rename_category(category_id: PathId, data: CategoryIn, services: ServicesDep):
    return services.catalog.rename_category(category_id, data.name)


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: PathId, services: ServicesDep) -> None:
    services.catalog.delete_category(category_id)
