from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas import CategoryOut, CategoryCreate
from app.db.session import get_db
from app.core.dependencies import create_category, get_categories, require_role
from app.db.models import User

router = APIRouter(prefix="/categories")

@router.post("/", response_model=CategoryOut)
async def create_category_api(
        category: CategoryCreate,
        db: AsyncSession = Depends(get_db),
        _: User = Depends(require_role("admin")),
):
    return await create_category(db, category)

@router.get("/", response_model=list[CategoryOut])
async def read_categories_api(
        db: AsyncSession = Depends(get_db)
):
    return await get_categories(db)