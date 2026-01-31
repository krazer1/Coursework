from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
import enum
from .Product import ProductOut


class OrderStatus(str, enum.Enum):
    new = "new"
    pending = "pending"
    paid = "paid"
    processing = "processing"
    completed = "completed"
    cancelled = "cancelled"


class OrderItemCreate(BaseModel):
    product_name: str
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    status: Optional[OrderStatus] = OrderStatus.new


class OrderItemRead(BaseModel):
    id: int
    product_name: str
    quantity: int
    product: Optional[ProductOut]

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: int
    user_id: Optional[int]
    created_at: datetime
    status: OrderStatus
    items: List[OrderItemRead]

    model_config = ConfigDict(from_attributes=True)


class OrderItemUpdate(BaseModel):
    product_name: str
    quantity: int


class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    order_items: Optional[List[OrderItemUpdate]] = None