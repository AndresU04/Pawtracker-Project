"""Medical records: staff of the animal's shelter (and admins) only."""
from datetime import date

from flask import Blueprint, g, jsonify
from sqlalchemy import select

from ..auth_utils import require_shelter_access, roles_required
from ..errors import ApiError
from ..extensions import db
from ..models import RECORD_TYPES, Animal, MedicalRecord
from ..validation import json_body, paginate, validate

bp = Blueprint("medical", __name__, url_prefix="/api/v1")

RECORD_SCHEMA = {
    "record_type": {"type": "str", "required": True, "choices": RECORD_TYPES, "lower": True},
    "description": {"type": "str", "required": True, "max_len": 500},
    "administered_on": {"type": "date"},
    "notes": {"type": "str", "max_len": 5000, "nullable": True},
}


def _animal_or_404(animal_id):
    animal = db.session.get(Animal, animal_id)
    if animal is None:
        raise ApiError(404, "not_found", "Animal not found.")
    return animal


def _record_or_404(record_id):
    record = db.session.get(MedicalRecord, record_id)
    if record is None:
        raise ApiError(404, "not_found", "Medical record not found.")
    return record


@bp.get("/animals/<int:animal_id>/medical-records")
@roles_required("staff", "admin")
def list_records(animal_id):
    animal = _animal_or_404(animal_id)
    require_shelter_access(animal.shelter_id)
    stmt = (
        select(MedicalRecord)
        .where(MedicalRecord.animal_id == animal.id)
        .order_by(MedicalRecord.administered_on.desc(), MedicalRecord.id.desc())
    )
    return jsonify(paginate(stmt, MedicalRecord.to_dict))


@bp.post("/animals/<int:animal_id>/medical-records")
@roles_required("staff", "admin")
def create_record(animal_id):
    animal = _animal_or_404(animal_id)
    require_shelter_access(animal.shelter_id)
    clean = validate(json_body(), RECORD_SCHEMA)
    clean.setdefault("administered_on", date.today())
    record = MedicalRecord(animal_id=animal.id, created_by=g.current_user.id, **clean)
    db.session.add(record)
    db.session.commit()
    return jsonify(record.to_dict()), 201


@bp.get("/medical-records/<int:record_id>")
@roles_required("staff", "admin")
def get_record(record_id):
    record = _record_or_404(record_id)
    require_shelter_access(record.animal.shelter_id)
    return jsonify(record.to_dict())


@bp.route("/medical-records/<int:record_id>", methods=["PUT", "PATCH"])
@roles_required("staff", "admin")
def update_record(record_id):
    record = _record_or_404(record_id)
    require_shelter_access(record.animal.shelter_id)
    clean = validate(json_body(), RECORD_SCHEMA, partial=True)
    for key, value in clean.items():
        setattr(record, key, value)
    db.session.commit()
    return jsonify(record.to_dict())


@bp.delete("/medical-records/<int:record_id>")
@roles_required("staff", "admin")
def delete_record(record_id):
    record = _record_or_404(record_id)
    require_shelter_access(record.animal.shelter_id)
    db.session.delete(record)
    db.session.commit()
    return "", 204
