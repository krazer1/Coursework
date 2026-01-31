import shutil
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from sqlalchemy.orm import selectinload
from fastapi import Depends, Request, HTTPException, status, UploadFile
from app.core.security import get_current_user
from app.core.config import settings


from typing import Optional, List

from app.db.models import Order, Product, Category, User, ProductImage, OrderStatus, OrderItem
from app.schemas import CategoryCreate, ProductCreate, OrderCreate, OrderUpdate
import httpx
import os

PAYKEEPER_URL = os.getenv("PAYKEEPER_URL", "https://demo.paykeeper.ru/create/")
SUCCESS_URL = os.getenv("PAYKEEPER_SUCCESS_URL", "http://localhost:5173/checkout/success")
FAIL_URL = os.getenv("PAYKEEPER_FAIL_URL", "http://localhost:5173/checkout/fail")


def require_role(*roles: str):
    def role_checker(
        user: User = Depends(get_current_user)
    ) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточные права доступа"
            )
        return user

    return role_checker

async def create_payment(order_id: int, amount: float, client_email: str, client_phone: str):
    payload = {
        "clientid": f"order-{order_id}",
        "orderid": str(order_id),
        "sum": str(amount),
        "service_name": "Оплата заказа",
        "client_email": client_email,
        "client_phone": client_phone,
        "success_url": SUCCESS_URL,  # ✅ редирект после оплаты
        "fail_url": FAIL_URL         # ❌ редирект при неудаче
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(PAYKEEPER_URL, data=payload)
        response.raise_for_status()
        data = response.json()

    return data["invoice_url"]

# --- USER CRUD ---
async def get_current_user_optional(request: Request) -> Optional[User]:
    try:
        return await get_current_user(request)
    except HTTPException:
        return None

# --- CATEGORY CRUD ---

async def create_category(db: AsyncSession, category: CategoryCreate):
    new_cat = Category(**category.model_dump())
    db.add(new_cat)
    await db.commit()
    await db.refresh(new_cat)
    return new_cat

async def get_categories(db: AsyncSession):
    result = await db.execute(select(Category))
    return list(result.scalars().all())

# --- PRODUCT CRUD ---

async def create_product(db: AsyncSession, product: ProductCreate):
    new_product = Product(**product.model_dump())
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    return new_product


async def get_product_with_images(db: AsyncSession, product_id: int):
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.images))
    )
    return result.scalar_one_or_none()


async def get_products(db: AsyncSession):
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Product)
        .options(selectinload(Product.images))
    )
    return list(result.scalars().all())

async def get_product(db: AsyncSession, product_id: int) -> Optional[Product]:
    result = await db.execute(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.images))
    )
    return result.scalar_one_or_none()

async def get_product_with_category(db: AsyncSession, product_id: int) -> Optional[Product]:
    result = await db.execute(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.images),
            selectinload(Product.cat)
        )
    )
    return result.scalar_one_or_none()

async def delete_product(db: AsyncSession, product_id: int):
    await db.execute(delete(Product).where(Product.id == product_id))
    await db.commit()

async def update_product(db: AsyncSession, product_id: int, updates: dict):
    result = await db.execute(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.images))
    )
    product = result.scalar_one_or_none()
    if product is None:
        return None

    for key, value in updates.items():
        setattr(product, key, value)

    await db.commit()
    await db.refresh(product)
    return product


async def upload_product_image(
        db: AsyncSession,
        product_id: int,
        file: UploadFile,
        media_dir: str = settings.PRODUCTS_MEDIA_DIR
) -> ProductImage:

    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    os.makedirs(media_dir, exist_ok=True)

    file_extension = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(media_dir, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    relative_path = f"/{settings.MEDIA_ROOT}/products/{filename}"

    image = ProductImage(
        product_id=product.id,
        image_url=relative_path
    )

    db.add(image)
    await db.commit()
    await db.refresh(image)

    return image

# --- ORDER CRUD ---

async def create_order(db: AsyncSession, order_data: OrderCreate, user_id: int):
    from sqlalchemy.orm import selectinload

    order = Order(user_id=user_id, status=order_data.status or OrderStatus.new)
    db.add(order)
    await db.flush()

    for item in order_data.items:
        db.add(OrderItem(
            order_id=order.id,
            product_name=item.product_name,
            quantity=item.quantity
        ))

    await db.commit()

    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
    )
    return result.scalar_one()


async def get_all_orders(db: AsyncSession) -> List[Order]:
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
        .order_by(Order.created_at.desc())
    )
    return result.scalars().unique().all()


async def get_orders_by_user(db: AsyncSession, user_id: int) -> List[Order]:
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
    )
    return result.scalars().unique().all()


async def update_order(db: AsyncSession, order_id: int, order_data: OrderUpdate):
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
    )
    order = result.scalar_one_or_none()
    if not order:
        return None

    for key, value in order_data.model_dump(exclude_unset=True).items():
        setattr(order, key, value)

    await db.commit()

    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
    )
    return result.scalar_one()


async def delete_order(db: AsyncSession, order_id: int):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        return False

    await db.delete(order)
    await db.commit()
    return True


async def get_order_by_id(db: AsyncSession, order_id: int) -> Optional[Order]:
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
    )
    return result.scalar_one_or_none()


async def get_order_with_permission(
        order_id: int,
        db: AsyncSession,
        current_user: User = Depends(get_current_user)
) -> Order:
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.user)
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заказа с таким id не существует"
        )

    if current_user.role != "admin" and order.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточные права доступа"
        )

    return order


async def get_category_with_products(db: AsyncSession, category_id: int) -> Optional[Category]:
    result = await db.execute(
        select(Category)
        .where(Category.id == category_id)
        .options(selectinload(Category.products))
    )
    return result.scalar_one_or_none()


async def get_category(db: AsyncSession, category_id: int) -> Optional[Category]:
    result = await db.execute(select(Category).where(Category.id == category_id))
    return result.scalar_one_or_none()