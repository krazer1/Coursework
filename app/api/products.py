from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import os
from app.db.session import get_db
from app.db.models import ProductImage, User
from app.core.dependencies import (
    create_product,
    get_product_with_images,
    get_products,
    delete_product,
    update_product,
    upload_product_image,
    require_role
)
from app.schemas import ProductOut, ProductCreate, ProductUpdate, ProductImageOut, ProductCreateResponse

router = APIRouter( prefix="/products")
MEDIA_DIR = "media/products"


@router.post("/", response_model=ProductCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_product_api(
    product: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    return await create_product(db, product)


@router.get("/", response_model=List[ProductOut])
async def read_products_api(
        db: AsyncSession = Depends(get_db)
):
    return await get_products(db)


@router.get("/{product_id}", response_model=ProductOut)
async def read_product_api(
        product_id: int,
        db: AsyncSession = Depends(get_db)
):
    product = await get_product_with_images(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        return product


@router.delete("/{product_id}")
async def delete_product_api(
        product_id: int,
        db: AsyncSession = Depends(get_db),
        _: User = Depends(require_role("admin"))
):
    await delete_product(db, product_id)
    return {"detail": "Product deleted"}


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product_api(
    product_id: int,
    updates: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    # исключаем поле available
    data = updates.model_dump(exclude_unset=True)
    data.pop("available", None)  # удаляем, если уже есть

    updated = await update_product(db, product_id, data)
    if updated is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return updated


@router.post(
    "/{product_id}/upload-image",
    response_model=ProductImageOut,
    status_code=status.HTTP_201_CREATED
)
async def upload_product_image_api(
    product_id: int,
    file: UploadFile = File(..., description="Изображение продукта"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    file_extension = os.path.splitext(file.filename)[1].lower()

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Недопустимый тип файла. Разрешены: {', '.join(allowed_extensions)}"
        )

    # Используем сервисную функцию
    image = await upload_product_image(db, product_id, file)

    return image


@router.delete("/images/{image_id}")
async def delete_product_image_api(
    image_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    image = await db.get(ProductImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    file_path = os.path.join(os.getcwd(), image.image_url.lstrip("/"))

    if os.path.exists(file_path):
        os.remove(file_path)

    await db.delete(image)
    await db.commit()

    return {"detail": "Image deleted"}
