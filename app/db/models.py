# app/models.py
from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, DateTime, func, Computed, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ENUM
from app.db.database import Base
import enum


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False, default="client")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=False), server_default=func.now())

    # Отношения
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    tittle = Column(String, nullable=False)

    # Отношения
    products = relationship("Product", back_populates="cat", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False, unique=True)
    price = Column(Integer, default=0)
    amount = Column(Integer, default=0)
    available = Column(Boolean, Computed("amount > 0", persisted=True), nullable=False)
    description = Column(String, server_default="Описание отсутствует")

    # Отношения
    cat = relationship("Category", back_populates="products")
    images = relationship("ProductImage", back_populates="product", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="product", foreign_keys="OrderItem.product_name")


class ProductImage(Base):
    __tablename__ = "product_images"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    image_url = Column(String, nullable=False)

    # Отношения
    product = relationship("Product", back_populates="images")


# Создаем ENUM тип для статусов заказов
OrderStatus = ENUM(
    'new', 'processing', 'completed', 'cancelled',
    name='orders_status',
    create_type=False  # Тип уже существует в БД
)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    status = Column(OrderStatus, nullable=False, server_default="new")
    total_amount = Column(Numeric(10, 2), server_default="0")

    # Отношения
    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_name = Column(String, ForeignKey("products.name"))
    quantity = Column(Integer, nullable=False)

    product = relationship("Product", lazy="selectin")
    order = relationship("Order", back_populates="items")
