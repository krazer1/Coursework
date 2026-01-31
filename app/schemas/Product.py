from pydantic import BaseModel, ConfigDict
from typing import Optional, List


class ProductBase(BaseModel):
    category: int
    name: str
    price: Optional[int] = 0
    amount: Optional[int] = 0
    description: Optional[str] = None


class ProductCreate(ProductBase):
    pass


class ProductCreateResponse(BaseModel):
    id: int
    category: int
    name: str
    price: int
    amount: int
    available: bool
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ProductImageOut(BaseModel):
    id: int
    image_url: str

    model_config = ConfigDict(from_attributes=True)


class ProductOut(ProductBase):
    id: int
    available: bool
    images: Optional[List[ProductImageOut]] = None  # Опционально

    model_config = ConfigDict(from_attributes=True)


class ProductUpdate(BaseModel):
    category: Optional[int] = None
    name: Optional[str] = None
    price: Optional[int] = None
    amount: Optional[int] = None
    description: Optional[str] = None


