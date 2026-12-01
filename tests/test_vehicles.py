import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

VEHICLE = {
    "vin": "123456789CAR",
    "manufacturer": "Toyota",
    "description": "Mom's Car",
    "horse_power": 240,
    "model_name": "Highlander",
    "model_year": 2010,
    "purchase_price": "25000.50",
    "fuel_type": "Hybrid",
}

JSON_HEADER = {"content-type": "application/json"}


# Setup
@pytest.fixture()
def client():
    # StaticPool makes every connection share the same in-memory database
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Use the test database instead of vehicles.db
    app.dependency_overrides[get_db] = override_get_db

    # No "with" here because it would run the lifespan against the real database
    yield TestClient(app)

    app.dependency_overrides.clear()
    engine.dispose()


# Helpers
def make_vehicle(**changes):
    return {**VEHICLE, **changes}


# Basic Endpoints
def test_root_and_health(client):
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "healthy"}


# POST
def test_create_vehicle(client):
    response = client.post("/vehicle", json=VEHICLE)

    assert response.status_code == 201

    body = response.json()
    assert body["id"] == 1
    assert body["vin"] == "123456789CAR"
    assert body["manufacturer"] == "Toyota"
    assert body["horse_power"] == 240

    # Decimal prices are returned as strings
    assert body["purchase_price"] == "25000.50"


def test_create_accepts_price_as_json_number(client):
    response = client.post("/vehicle", json=make_vehicle(purchase_price=25000.5))

    assert response.status_code == 201
    assert response.json()["purchase_price"] == "25000.50"


def test_create_duplicate_vin_returns_409(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.post("/vehicle", json=VEHICLE)

    assert response.status_code == 409


def test_create_duplicate_vin_is_case_insensitive(client):
    client.post("/vehicle", json=make_vehicle(vin="ABC123"))

    response = client.post("/vehicle", json=make_vehicle(vin="abc123"))

    assert response.status_code == 409

    # The second vehicle was not saved
    assert len(client.get("/vehicle").json()) == 1


# GET
def test_get_all_when_empty(client):
    response = client.get("/vehicle")

    assert response.status_code == 200
    assert response.json() == []


def test_get_all_returns_every_vehicle(client):
    client.post("/vehicle", json=make_vehicle(vin="VIN1"))
    client.post("/vehicle", json=make_vehicle(vin="VIN2"))

    response = client.get("/vehicle")

    assert response.status_code == 200

    # Check that both vehicles were returned, regardless of order
    assert {v["vin"] for v in response.json()} == {"VIN1", "VIN2"}


def test_get_by_vin(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.get("/vehicle/123456789CAR")

    assert response.status_code == 200
    assert response.json()["model_name"] == "Highlander"


def test_get_by_vin_is_case_insensitive(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.get("/vehicle/123456789car")

    assert response.status_code == 200
    assert response.json()["vin"] == "123456789CAR"


def test_get_unknown_vin_returns_404(client):
    response = client.get("/vehicle/DOESNOTEXIST")

    assert response.status_code == 404
    assert "detail" in response.json()


# PUT
def test_update_vehicle(client):
    client.post("/vehicle", json=VEHICLE)

    updated = make_vehicle(horse_power=300, description="Dad's Car")
    response = client.put("/vehicle/123456789CAR", json=updated)

    assert response.status_code == 200
    assert response.json()["horse_power"] == 300

    # The same record was updated, not a new one
    assert response.json()["id"] == 1

    # Verify that the change was saved
    assert client.get("/vehicle/123456789CAR").json()["description"] == "Dad's Car"


def test_update_vehicle_keeps_same_vin(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.put(
        "/vehicle/123456789CAR",
        json=make_vehicle(horse_power=300)
    )

    assert response.status_code == 200
    assert response.json()["vin"] == "123456789CAR"


def test_update_does_not_create_new_vehicle(client):
    client.post("/vehicle", json=VEHICLE)

    client.put(
        "/vehicle/123456789CAR",
        json=make_vehicle(horse_power=300)
    )

    assert len(client.get("/vehicle").json()) == 1


def test_update_finds_vehicle_case_insensitively(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.put(
        "/vehicle/123456789car",
        json=make_vehicle(horse_power=111)
    )

    assert response.status_code == 200
    assert response.json()["horse_power"] == 111


def test_update_unknown_vin_returns_404(client):
    response = client.put("/vehicle/DOESNOTEXIST", json=VEHICLE)

    assert response.status_code == 404


def test_update_to_vin_that_already_exists_returns_409(client):
    client.post("/vehicle", json=make_vehicle(vin="VIN1"))
    client.post("/vehicle", json=make_vehicle(vin="VIN2"))

    # Change VIN2 to VIN1
    response = client.put("/vehicle/VIN2", json=make_vehicle(vin="VIN1"))

    assert response.status_code == 409

    # VIN2 is still there after the failed update
    assert client.get("/vehicle/VIN2").status_code == 200


def test_update_with_invalid_body_returns_422(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.put(
        "/vehicle/123456789CAR",
        json={"vin": "123456789CAR"}
    )

    assert response.status_code == 422


# DELETE
def test_delete_vehicle(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.delete("/vehicle/123456789CAR")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/vehicle/123456789CAR").status_code == 404


def test_delete_vehicle_is_case_insensitive(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.delete("/vehicle/123456789car")

    assert response.status_code == 204
    assert client.get("/vehicle").json() == []


def test_delete_unknown_vin_returns_404(client):
    response = client.delete("/vehicle/DOESNOTEXIST")

    assert response.status_code == 404


def test_deleted_vin_can_be_reused(client):
    client.post("/vehicle", json=VEHICLE)
    client.delete("/vehicle/123456789CAR")

    response = client.post("/vehicle", json=VEHICLE)

    assert response.status_code == 201


# 400 Bad Request (can't parse the body as a Vehicle)
@pytest.mark.parametrize(
    "body",
    [
        # Malformed JSON
        "{this is not json",
        "",
        # Valid JSON, but not a Vehicle representation
        "[]",
        '"just a string"',
    ],
)
def test_post_unparseable_body_returns_400(client, body):
    response = client.post(
        "/vehicle",
        content=body,
        headers=JSON_HEADER
    )

    assert response.status_code == 400
    assert "detail" in response.json()


def test_put_unparseable_body_returns_400(client):
    client.post("/vehicle", json=VEHICLE)

    response = client.put(
        "/vehicle/123456789CAR",
        content="{oops",
        headers=JSON_HEADER
    )

    assert response.status_code == 400


# 422 Unprocessable Entity (valid Vehicle JSON, but invalid values)
def test_missing_fields_returns_422(client):
    response = client.post("/vehicle", json={})

    assert response.status_code == 422

    # One error for each of the 8 required fields
    assert len(response.json()["detail"]) == 8


@pytest.mark.parametrize(
    "field",
    [
        "vin",
        "manufacturer",
        "description",
        "horse_power",
        "model_name",
        "model_year",
        "purchase_price",
        "fuel_type",
    ],
)
def test_null_field_returns_422(client, field):
    response = client.post("/vehicle", json=make_vehicle(**{field: None}))

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("horse_power", "abc"),
        ("horse_power", 1.5),
        ("model_year", "twenty"),
        ("purchase_price", "abc"),
        ("vin", 12345),
    ],
)
def test_wrong_type_returns_422(client, field, bad_value):
    response = client.post("/vehicle", json=make_vehicle(**{field: bad_value}))

    assert response.status_code == 422


@pytest.mark.parametrize("horse_power", [0, -50])
def test_horse_power_must_be_positive(client, horse_power):
    response = client.post("/vehicle", json=make_vehicle(horse_power=horse_power))

    assert response.status_code == 422


def test_purchase_price_cannot_be_negative(client):
    response = client.post("/vehicle", json=make_vehicle(purchase_price="-1.00"))

    assert response.status_code == 422


def test_invalid_vehicle_is_not_saved(client):
    client.post("/vehicle", json=make_vehicle(horse_power=-50))

    assert client.get("/vehicle").json() == []


def test_422_response_is_json_with_details(client):
    response = client.post("/vehicle", json=make_vehicle(horse_power=-50))

    assert response.headers["content-type"] == "application/json"
    assert response.json()["detail"][0]["loc"] == ["body", "horse_power"]
