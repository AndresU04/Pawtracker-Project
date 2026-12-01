"""Shared fixtures. Tests use an isolated in-memory SQLite DB (TestConfig)."""
from types import SimpleNamespace

import pytest

from app import create_app
from app.extensions import db
from app.models import Animal, Shelter, User

PASSWORD = "Passw0rd!test"


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def world(app):
    """Two shelters, one user per role, and one available dog in shelter A."""
    shelter_a = Shelter(name="Shelter A", city="Riverside")
    shelter_b = Shelter(name="Shelter B", city="Fullerton")
    db.session.add_all([shelter_a, shelter_b])
    db.session.flush()

    def make_user(email, role, shelter=None):
        user = User(email=email, full_name=email.split("@")[0], role=role,
                    shelter_id=shelter.id if shelter else None)
        user.set_password(PASSWORD)
        db.session.add(user)
        return user

    admin = make_user("admin@test.io", "admin")
    staff_a = make_user("staff_a@test.io", "staff", shelter_a)
    staff_b = make_user("staff_b@test.io", "staff", shelter_b)
    adopter1 = make_user("adopter1@test.io", "adopter")
    adopter2 = make_user("adopter2@test.io", "adopter")
    animal = Animal(shelter_id=shelter_a.id, name="Rex", species="dog", breed="Beagle",
                    age_months=24, status="available")
    db.session.add(animal)
    db.session.commit()
    return SimpleNamespace(
        shelter_a=shelter_a.id, shelter_b=shelter_b.id, animal=animal.id,
        admin=admin.email, staff_a=staff_a.email, staff_b=staff_b.email,
        adopter1=adopter1.email, adopter2=adopter2.email,
    )


@pytest.fixture()
def auth(client):
    def _auth(email):
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert resp.status_code == 200, resp.get_json()
        return {"Authorization": "Bearer " + resp.get_json()["access_token"]}

    return _auth
