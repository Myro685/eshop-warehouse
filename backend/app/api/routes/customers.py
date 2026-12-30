"""Zákazníci. Endpoint na smazání tu záměrně není."""

from fastapi import APIRouter

from app.api.deps import PathId, ServicesDep
from app.api.schemas import CustomerIn, CustomerOut
from app.services.customers import CustomerData

router = APIRouter(prefix="/customers", tags=["Zákazníci"])


@router.get("", response_model=list[CustomerOut])
def list_customers(
    services: ServicesDep, search: str | None = None, include_inactive: bool = False
):
    return services.customers.list_customers(search, include_inactive)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(data: CustomerIn, services: ServicesDep):
    return services.customers.create(CustomerData(**data.model_dump()))


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: PathId, services: ServicesDep):
    return services.customers.get(customer_id)


@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: PathId, data: CustomerIn, services: ServicesDep):
    return services.customers.update(customer_id, CustomerData(**data.model_dump()))
