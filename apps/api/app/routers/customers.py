import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Customer
from app.schemas import CustomerCreate, CustomerOut

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


@router.post("", response_model=CustomerOut, status_code=201)
async def create_customer(payload: CustomerCreate, session: AsyncSession = Depends(get_db)):
    customer = Customer(name=payload.name)
    session.add(customer)
    await session.commit()
    await session.refresh(customer)
    return customer


@router.get("/{customer_id}", response_model=CustomerOut)
async def get_customer(customer_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    customer = await session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(404, "customer not found")
    return customer
