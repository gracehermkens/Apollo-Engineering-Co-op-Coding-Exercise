from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal

class VehicleCreate(BaseModel):
    vin: str
    manufacturer: str
    description: str
    horse_power: int = Field(gt = 0)
    model_name: str
    model_year: int
    purchase_price: Decimal = Field(ge = 0)
    fuel_type: str

class VehicleResponse(BaseModel):
    id: int
    vin: str
    manufacturer: str
    description: str
    horse_power: int
    model_name: str
    model_year: int
    purchase_price: Decimal
    fuel_type: str

    model_config = ConfigDict(from_attributes=True)
