# PawTrack: Pet Adoption & Shelter Management API

A Flask + MySQL REST API for animal shelters: shelters, animals, medical records, and
adoption applications, with JWT auth, role-based permissions, transactional approvals,
and a Redis-cached public catalog.

**Stack:** Python 3.12+, Flask (application factory + blueprints), SQLAlchemy 2, MySQL 8,
Redis (optional cache), PyJWT, pytest.

## Quick start

Requires Python 3.12+ and either Docker (easiest) or a local MySQL 8 server.

```bash
# 1. Virtual environment + dependencies
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Start MySQL + Redis (skip if you already run your own)
docker compose up -d

# 3. Configure environment
cp .env.example .env
#    then edit .env: set SECRET_KEY, e.g.
#    python -c "import secrets; print(secrets.token_urlsafe(48))"

# 4. Create tables and load sample data
flask --app run init-db
flask --app run seed-db

# 5. Run the service  ->  http://127.0.0.1:5000
flask --app run run

# 6. Run the tests (separate in-memory SQLite config; never touches your data)
pytest
```

Without Docker: create a MySQL database and user manually, e.g.
`CREATE DATABASE pawtrack CHARACTER SET utf8mb4; CREATE USER 'pawtrack'@'%' IDENTIFIED BY 'pawtrack'; GRANT ALL ON pawtrack.* TO 'pawtrack'@'%';`
and set `CACHE_BACKEND=none` in `.env` if you do not want Redis.

Check it works: `curl http://127.0.0.1:5000/api/v1/health` returns `{"status":"ok"}`.

### Demo accounts (created by `seed-db`, password `Password123!`, local demo only)

| Email | Role |
|---|---|
| admin@pawtrack.test | admin |
| staff1@pawtrack.test | staff (Riverside Animal Haven) |
| staff2@pawtrack.test | staff (Fullerton Friends Rescue) |
| adopter1@pawtrack.test, adopter2@pawtrack.test | adopter |

Both adopters already have a pending application for Buddy (animal 1), so you can demo
approve -> competing application auto-rejected immediately.

## Example requests

Full curl examples for **every endpoint** are in [`docs/API_EXAMPLES.md`](docs/API_EXAMPLES.md).

```bash
BASE=http://127.0.0.1:5000/api/v1
curl "$BASE/animals?species=dog&status=available&per_page=5"        # public, cached
TOKEN=$(curl -s -X POST $BASE/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"staff1@pawtrack.test","password":"Password123!"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -X POST $BASE/applications/1/approve -H "Authorization: Bearer $TOKEN"
```

## Endpoint summary

| Method | Path | Auth |
|---|---|---|
| GET | `/api/v1/health` | public |
| POST | `/api/v1/auth/register` | public (always creates role `adopter`) |
| POST | `/api/v1/auth/login` | public |
| GET | `/api/v1/auth/me` | any logged-in user |
| GET | `/api/v1/users` | admin |
| PATCH | `/api/v1/users/<id>` | admin (assign role / shelter) |
| GET | `/api/v1/shelters`, `/api/v1/shelters/<id>` | public |
| POST | `/api/v1/shelters` | admin |
| PUT/PATCH | `/api/v1/shelters/<id>` | admin, or staff of that shelter |
| DELETE | `/api/v1/shelters/<id>` | admin (409 if it still has animals/staff) |
| GET | `/api/v1/animals` (filters, sort, pagination), `/api/v1/animals/<id>` | public, Redis-cached |
| POST | `/api/v1/animals` | staff (own shelter) / admin |
| PUT/PATCH/DELETE | `/api/v1/animals/<id>` | staff of that shelter / admin |
| GET/POST | `/api/v1/animals/<id>/medical-records` | staff of that shelter / admin |
| GET/PUT/PATCH/DELETE | `/api/v1/medical-records/<id>` | staff of that shelter / admin |
| POST | `/api/v1/applications` | any logged-in user |
| GET | `/api/v1/applications` | scoped: own / own shelter's / all (admin) |
| GET | `/api/v1/applications/<id>` | applicant, shelter staff, admin |
| PUT/PATCH | `/api/v1/applications/<id>` | applicant (pending only) / admin |
| DELETE | `/api/v1/applications/<id>` | applicant (pending only), shelter staff, admin; never when approved |
| POST | `/api/v1/applications/<id>/approve` , `/reject` | staff of that shelter / admin |

**Conventions:** JSON everywhere. Errors: `{"error": {"code", "message", "details?"}}`.
`400` malformed JSON / bad query param, `401` missing/invalid token, `403` not allowed,
`404` not found, `409` state conflict (duplicate, already adopted), `422` field validation.
List endpoints return `{items, page, per_page, total, pages}` (`?page=`, `?per_page=` max 100).

Animal list filters: `species`, `status`, `shelter_id`, `breed`, `q` (name/breed contains),
`min_age_months`, `max_age_months`, `sort` (`created_at|age_months|name`, prefix `-` for desc).

## Project layout

```
app/
  __init__.py        application factory (create_app)
  config.py          env-driven config + TestConfig
  models.py          schema (Shelter, User, Animal, MedicalRecord, AdoptionApplication)
  auth_utils.py      JWT, @login_required, @roles_required, shelter ownership checks
  validation.py      request validation + pagination
  errors.py          uniform JSON errors
  cache.py           Redis / memory / null cache, versioned-key invalidation
  seed.py, cli.py    sample data + `init-db` / `seed-db` commands
  blueprints/        auth, users, shelters, animals, medical, applications
tests/               pytest suite (SQLite in-memory) + optional MySQL concurrency test
docs/API_EXAMPLES.md curl for every endpoint
```

## Design notes (for the report)

**Transactional consistency.** Approving an application runs in one DB transaction:
lock the animal row (`SELECT ... FOR UPDATE`), lock the application row, verify
`application.status == pending` and `animal.status == available`, then set application
`approved`, animal `adopted`, and auto-reject all other pending applications for that animal,
then commit. Creating an application locks the same animal row, so duplicate and
"apply to an already adopted animal" races are serialized too. Lock order is always
animal then application (no deadlocks). Post-lock reads are locking reads because MySQL's
default REPEATABLE READ can otherwise return a stale snapshot.
Run the real concurrency test (6 simultaneous approvals -> exactly one 200, five 409s):

```bash
TEST_DATABASE_URL=mysql+pymysql://pawtrack:pawtrack@127.0.0.1:3306/pawtrack_test pytest tests/test_concurrency.py
```
(Use a throwaway database; it drops all tables. Create it first, and grant the user access.)

**Indexes** (`models.py`): `(species,status)`, `(shelter_id,status)`, `(status,created_at)`,
`(breed)` on animals; `(animal_id,status)` and `(applicant_id,created_at)` on applications.
Note that `q=` uses `LIKE '%term%'`, which cannot use a B-tree index; at scale it would move to
a FULLTEXT index or a search engine.

**Caching.** `GET /animals` and `GET /animals/<id>` are cached (TTL `CACHE_TTL_SECONDS`).
Keys embed a namespace version; every catalog write (create/update/delete animal, approval)
bumps the version, instantly invalidating all list/detail entries without key scanning.
Responses carry `X-Cache: HIT|MISS`. If Redis is down the service falls back to MySQL.

**Read replicas (evaluated, not implemented).** Public browsing is read-heavy and tolerant of
slight staleness, so `GET /animals*` is the natural candidate to route to a replica, while
approvals/applications stay on the primary (they need read-your-writes and locks). Cost: replication lag
and a second read connection to manage.

**Security.** Passwords hashed with salted scrypt (Werkzeug); JWT (HS256, short expiry) signed with
`SECRET_KEY` from the environment; the user is re-loaded from the DB on every request so
role changes apply immediately; self-registration can only create `adopter`; login returns the
same 401 for unknown email vs wrong password. No secrets in Git (`.env` is ignored).

**Known limitations / future work.** No refresh tokens or token revocation; no rate limiting on
login; medical records are staff-only (public vaccination summaries could be added);
schema is created with `create_all()` rather than migrations (Alembic would be the next step).
