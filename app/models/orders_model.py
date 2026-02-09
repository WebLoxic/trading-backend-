
#orders_models.py 

from sqlalchemy import (
    Column, Integer, String, DateTime, Float
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func, text
from app.db import Base


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    symbol = Column(String(64), index=True)
    side = Column(String(8))
    qty = Column(Float)
    price = Column(Float)
    status = Column(String(32), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class OrderEvent(Base):
    __tablename__ = "order_events"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, index=True)
    event = Column(String(64))

    payload = Column(
        JSONB,
        server_default=text("'{}'::jsonb")   # ✅ FINAL FIX
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())
