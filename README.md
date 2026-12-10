# CRUD Demo - Backend (FastAPI)

Products with two roles. A small, predictable API built to be tested.

| Role | Can do |
|---|---|
| `ADMIN` | list, view, **create, update, delete** products |
| `USER`  | list and view products only (writes return 403) |

Demo accounts (created automatically when the database is empty):

| Email | Password | Role |
|---|---|---|
| `admin@example.com` | `Admin@123` | ADMIN |
| `user@example.com`  | `User@123`  | USER  |

Three products are seeded too: Laptop, Wireless Mouse, Mechanical Keyboard.

## Run

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 9000
```

- API: http://localhost:9000/api
- Swagger UI: http://localhost:9000/docs
- OpenAPI JSON: http://localhost:9000/openapi.json (use this as the Swagger URL in the testing platform)

The database is a local SQLite file (`app.db`, git-ignored). Delete it to reset to the seed data.

## Endpoints

| Method | Path | Who | Success | Errors |
|---|---|---|---|---|
| GET | `/api/health` | anyone | 200 | |
| POST | `/api/auth/login` | anyone | 200 `{access_token, token_type, user}` | 401 wrong email/password, 422 missing field |
| GET | `/api/auth/me` | signed in | 200 | 401 |
| GET | `/api/products?search=` | signed in | 200 list | 401 |
| GET | `/api/products/{id}` | signed in | 200 | 401, 404 |
| POST | `/api/products` | ADMIN | 201 | 401, 403, 409 duplicate name, 422 invalid |
| PUT | `/api/products/{id}` | ADMIN | 200 | 401, 403, 404, 409, 422 |
| DELETE | `/api/products/{id}` | ADMIN | 204 | 401, 403, 404 |

Product rules: `name` 1-100 chars (unique, case-insensitive, trimmed), `description` up to 500, `price` 0 to 1,000,000, `quantity` whole number 0 to 1,000,000.

## Tests

```powershell
python -m pytest
```

Configuration is read from environment variables (see `.env.example`); every value has a working default.
