from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from typing import List
from app.schemas import OrderUpdate
from app.db.models import User, Order
from app.schemas import OrderCreate, OrderRead
from app.core.security import get_current_user
from app.core.dependencies import (
    create_order,
    update_order,
    delete_order,
    get_all_orders,
    get_orders_by_user,
    get_order_by_id,
    get_order_with_permission,
    require_role
)

router = APIRouter(prefix="/orders")

@router.post("/", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_order_api(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await create_order(db, order_data, user_id = current_user.id)

@router.get("/", response_model=List[OrderRead])
async def read_all_orders_api(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    return await get_all_orders(db)

@router.get("/my/orders", response_model=List[OrderRead])
async def read_my_orders_api(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_orders_by_user(db, current_user.id)

@router.get("/{order_id}", response_model=OrderRead)
async def read_order_api(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = await get_order_with_permission(order_id, db, current_user)
    return order

@router.put("/{order_id}", response_model=OrderRead)
async def update_order_api(
    order_id: int,
    order_data: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    updated = await update_order(db, order_id, order_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Order not found")
    return updated


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order_api(
        order_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    # Проверяем доступ через вашу функцию
    order = await get_order_with_permission(order_id, db, current_user)

    # Удаляем
    await db.delete(order)
    await db.commit()


@router.get("/statuses")
async def get_order_statuses(
    _: User = Depends(require_role("admin")),
):
    return [
        {"id": 1, "name": "Новый"},
        {"id": 2, "name": "В обработке"},
        {"id": 3, "name": "Завершён"},
    ]
