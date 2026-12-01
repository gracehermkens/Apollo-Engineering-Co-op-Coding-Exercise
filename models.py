from sqlalchemy import String, Integer, Numeric, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from decimal import Decimal

from database import Base

class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    vin: Mapped[str] = mapped_column(String, nullable=False)

    manufacturer: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str] = mapped_column(String, nullable=False)

    horse_power: Mapped[int] = mapped_column(Integer, nullable=False)

    model_name: Mapped[str] = mapped_column(String, nullable=False)

    model_year: Mapped[int] = mapped_column(Integer, nullable=False)

    purchase_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    fuel_type: Mapped[str] = mapped_column(String, nullable=False)

    __table_args__ = (Index("uq_vehicles_vin_lower", func.lower(vin), unique=True),)

        