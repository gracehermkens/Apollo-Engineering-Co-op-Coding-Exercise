
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, status, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from database import create_tables, get_db
from models import Vehicle
from schemas import VehicleCreate, VehicleResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield

app = FastAPI(
    title="Apollo Vehicle Code Challenge",
    description="A REST API for managing vehicle records",
    version="1.0.0",
    lifespan=lifespan
)


# Helpers
def find_vehicle(vin: str, db: Session):
    vehicle = db.query(Vehicle).filter(func.lower(Vehicle.vin) == vin.lower()).first()

    if vehicle is None:
        raise HTTPException(status_code = 404, detail = "Vehicle not found!"
        )

    return vehicle

def handle_duplicate_vin_error(db: Session):
    db.rollback()
    raise HTTPException(status_code = 409, detail = "A vehicle with this VIN exists already")


# Basic Endpoints
@app.get("/")
def read_root():
    return {"message": "Apollo Vehicle Code Challenge is running!!"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Vehicle Endpoints
@app.get("/vehicle", response_model = list[VehicleResponse])
def get_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).all()

@app.post("/vehicle", response_model = VehicleResponse, status_code = status.HTTP_201_CREATED)
def create_vehicle(vehicle: VehicleCreate, db: Session = Depends(get_db)):
    new_vehicle = Vehicle(
        vin=vehicle.vin,
        manufacturer=vehicle.manufacturer,
        description=vehicle.description,
        horse_power=vehicle.horse_power,
        model_name=vehicle.model_name,
        model_year=vehicle.model_year,
        purchase_price=vehicle.purchase_price,
        fuel_type=vehicle.fuel_type
    )

    try:
        db.add(new_vehicle)
        db.commit()
        db.refresh(new_vehicle)
    except IntegrityError:
        handle_duplicate_vin_error(db)

    return new_vehicle

@app.get("/vehicle/{vin}", response_model=VehicleResponse)
def get_vehicle(vin: str, db: Session = Depends(get_db)):
    return find_vehicle(vin, db)


@app.put("/vehicle/{vin}", response_model = VehicleResponse)
def update_vehicle(vin: str, vehicle_data: VehicleCreate, db: Session = Depends(get_db)):
    vehicle = find_vehicle(vin, db)

    vehicle.vin = vehicle_data.vin
    vehicle.manufacturer = vehicle_data.manufacturer
    vehicle.description = vehicle_data.description
    vehicle.horse_power = vehicle_data.horse_power
    vehicle.model_name = vehicle_data.model_name
    vehicle.model_year = vehicle_data.model_year
    vehicle.purchase_price = vehicle_data.purchase_price
    vehicle.fuel_type = vehicle_data.fuel_type

    try:
        db.commit()
        db.refresh(vehicle)
    except IntegrityError:
        handle_duplicate_vin_error(db)

    return vehicle


@app.delete("/vehicle/{vin}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(vin: str, db: Session = Depends(get_db)):
    vehicle = find_vehicle(vin, db)

    db.delete(vehicle)
    db.commit()


# Validation Error Handling
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    unparseable = False
    for error in exc.errors():
        body_missing = error["type"] == "missing" and error["loc"] == ("body",)
        if error["type"] in ("json_invalid", "model_attributes_type") or body_missing:
            unparseable = True
            break

    if unparseable:
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON request body"})

    return JSONResponse(status_code = 422, content = {"detail": jsonable_encoder(exc.errors())})
