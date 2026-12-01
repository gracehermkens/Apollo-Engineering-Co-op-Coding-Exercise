# Grace Hermkens: Apollo Vehicle Code Challenge

A small REST API for managing vehicle records (create, read, update, delete), built with **FastAPI**, **SQLAlchemy** and **SQLite**.

Each vehicle is uniquely identified by its VIN (case-insensitive), and the API addresses vehicles by their VIN.

## Tech stack

| Piece | Used for |
| --- | --- |
| FastAPI | Web framework and request routing |
| Pydantic | Request/response validation (`schemas.py`) |
| SQLAlchemy | Database access / ORM (`models.py`, `database.py`) |
| SQLite | Database (a single file, `vehicles.db`, so there is nothing extra to install) |
| Uvicorn | Server used to run the app |
| pytest | Tests |

## Set up

You need Python 3 (developed and tested on 3.13). From the project folder:

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
# For information on dependencies please read requirements.txt
pip install -r requirements.txt

# 3. Start the server
uvicorn main:app --reload
```

The API is now running at <http://127.0.0.1:8000>.

- Interactive Swagger API docs (try the endpoints in your browser): <http://127.0.0.1:8000/docs>

The database file `vehicles.db` is created automatically the first time the server starts. To reset all data, stop the server and delete that file!

## Running the tests

```bash
pytest
```

The tests use a temporary in-memory database, so they never touch `vehicles.db`.

## API

| Method | URI | Success | Description |
| --- | --- | --- | --- |
| `GET` | `/vehicle` | `200 OK` | List all vehicles |
| `POST` | `/vehicle` | `201 Created` | Create a vehicle; the server assigns an `id` |
| `GET` | `/vehicle/{vin}` | `200 OK` | Get one vehicle by VIN |
| `PUT` | `/vehicle/{vin}` | `200 OK` | Replace a vehicle's fields |
| `DELETE` | `/vehicle/{vin}` | `204 No Content` | Delete a vehicle (empty response body) |
| `GET` | `/health` | `200 OK` | Health check |

### Vehicle fields

| Field | Type | Rules |
| --- | --- | --- |
| `vin` | string | Required. Unique, **case-insensitive** |
| `manufacturer` | string | Required |
| `description` | string | Required |
| `horse_power` | integer | Required, must be greater than 0 |
| `model_name` | string | Required |
| `model_year` | integer | Required |
| `purchase_price` | decimal | Required, must be 0 or more |
| `fuel_type` | string | Required |

Responses also include the server-assigned `id`.

### Example

```bash
# Create a vehicle
curl -X POST http://127.0.0.1:8000/vehicle \
  -H "Content-Type: application/json" \
  -d '{
        "vin": "123456789CAR",
        "manufacturer": "Toyota",
        "description": "Family SUV",
        "horse_power": 240,
        "model_name": "Highlander",
        "model_year": 2010,
        "purchase_price": "25000.50",
        "fuel_type": "Hybrid"
      }'

# Get it back (VIN lookups ignore upper/lower case)
curl http://127.0.0.1:8000/vehicle/123456789car

# Delete it
curl -X DELETE http://127.0.0.1:8000/vehicle/123456789CAR
```

### Error responses

Every error is JSON with a `detail` field.

| Status | When |
| --- | --- |
| `400 Bad Request` | The body can't be read as a JSON vehicle: broken JSON, an empty body, or JSON that isn't an object (e.g. `[]`) |
| `404 Not Found` | No vehicle with that VIN (`GET`, `PUT`, `DELETE`) |
| `409 Conflict` | The VIN already belongs to another vehicle (`POST`, or a `PUT` that changes the VIN) |
| `422 Unprocessable Entity` | The body is valid JSON but a field is missing, `null`, the wrong type, or breaks a rule (e.g. negative horse power). `detail` is a list saying which fields failed and why |

## Design decisions

- **Case-insensitive unique VIN:** The database has a unique index on `lower(vin)`, so duplicates are blocked at the database level and not just in application code. Lookups also compare `lower(vin)`. If an insert or update hits the index, the app rolls back and returns `409`. There is no "check, then insert" step, so two simultaneous requests can't both succeed!
- **400 vs 422:** FastAPI returns `422` for every bad request by default. A custom handler in `main.py` returns `400` when the body can't be parsed as a vehicle at all, and keeps `422` for a body that parses but has invalid values.
- **Prices are returned as strings:** (e.g. `"25000.50"`). Pydantic serializes `Decimal` as a string so money values never go through floating point. The API accepts either a number or a string as input.
- **`PUT` replaces the whole vehicle:** (all fields are required), including the VIN. Changing the VIN to one that already exists returns `409`.
- **Separate request and response models:** `VehicleCreate` is what clients send; `VehicleResponse` adds the `id`.
- **Tests use dependency overrides:** The test fixture swaps the real database for a fresh in-memory one per test, so tests are isolated and fast.

## Project structure

```
.
├── main.py             # FastAPI app, endpoints, error handling
├── models.py           # SQLAlchemy Vehicle table
├── schemas.py          # Pydantic request/response models and validation
├── database.py         # Engine, session, and table creation
├── tests/ 
│   └──test_vehicles.py # pytest tests
├── pytest.ini          # Lets pytest import the modules from the project root
├── requirements.txt    # Pinned dependencies
└── README.md
```