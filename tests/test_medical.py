REC = {"record_type": "vaccination", "description": "Rabies", "administered_on": "2026-01-15"}


def _url(animal_id):
    return f"/api/v1/animals/{animal_id}/medical-records"


def test_staff_crud_flow(client, world, auth):
    h = auth(world.staff_a)
    created = client.post(_url(world.animal), json=REC, headers=h)
    assert created.status_code == 201
    rid = created.get_json()["id"]

    listing = client.get(_url(world.animal), headers=h).get_json()
    assert listing["total"] == 1

    assert client.get(f"/api/v1/medical-records/{rid}", headers=h).status_code == 200
    upd = client.patch(f"/api/v1/medical-records/{rid}", json={"notes": "booster in 1y"}, headers=h)
    assert upd.status_code == 200 and upd.get_json()["notes"] == "booster in 1y"
    assert client.delete(f"/api/v1/medical-records/{rid}", headers=h).status_code == 204
    assert client.get(f"/api/v1/medical-records/{rid}", headers=h).status_code == 404


def test_requires_auth_and_staff_role(client, world, auth):
    assert client.get(_url(world.animal)).status_code == 401
    assert client.post(_url(world.animal), json=REC).status_code == 401
    assert client.get(_url(world.animal), headers=auth(world.adopter1)).status_code == 403
    assert client.post(_url(world.animal), json=REC, headers=auth(world.adopter1)).status_code == 403


def test_other_shelter_staff_forbidden(client, world, auth):
    rid = client.post(_url(world.animal), json=REC, headers=auth(world.staff_a)).get_json()["id"]
    h = auth(world.staff_b)
    assert client.post(_url(world.animal), json=REC, headers=h).status_code == 403
    assert client.get(f"/api/v1/medical-records/{rid}", headers=h).status_code == 403
    assert client.delete(f"/api/v1/medical-records/{rid}", headers=h).status_code == 403


def test_admin_allowed(client, world, auth):
    assert client.post(_url(world.animal), json=REC, headers=auth(world.admin)).status_code == 201


def test_validation(client, world, auth):
    h = auth(world.staff_a)
    bad = client.post(_url(world.animal), json={"record_type": "magic", "administered_on": "yesterday"}, headers=h)
    assert bad.status_code == 422
    assert {"record_type", "description", "administered_on"} <= set(bad.get_json()["error"]["details"])
    assert client.post(_url(9999), json=REC, headers=h).status_code == 404
