"""Sample data for demos/grading. Demo passwords below are for LOCAL DEMO ONLY."""
from datetime import date, timedelta

from .extensions import db
from .models import AdoptionApplication, Animal, MedicalRecord, Shelter, User

DEMO_PASSWORD = "Password123!"


def _user(email, name, role, shelter=None):
    u = User(email=email, full_name=name, role=role, shelter_id=shelter.id if shelter else None)
    u.set_password(DEMO_PASSWORD)
    return u


def seed():
    if db.session.query(Shelter).count() > 0:
        return False

    riverside = Shelter(
        name="Riverside Animal Haven", city="Riverside", address="123 Mission Inn Ave",
        phone="951-555-0100", email="hello@riversidehaven.example",
    )
    fullerton = Shelter(
        name="Fullerton Friends Rescue", city="Fullerton", address="800 N State College Blvd",
        phone="714-555-0199", email="info@fullertonfriends.example",
    )
    db.session.add_all([riverside, fullerton])
    db.session.flush()

    admin = _user("admin@pawtrack.test", "Alex Admin", "admin")
    staff1 = _user("staff1@pawtrack.test", "Sam Staff (Riverside)", "staff", riverside)
    staff2 = _user("staff2@pawtrack.test", "Sky Staff (Fullerton)", "staff", fullerton)
    adopter1 = _user("adopter1@pawtrack.test", "Ava Adopter", "adopter")
    adopter2 = _user("adopter2@pawtrack.test", "Ben Buyer-of-Treats", "adopter")
    db.session.add_all([admin, staff1, staff2, adopter1, adopter2])
    db.session.flush()

    rows = [
        (riverside, "Buddy", "dog", "Labrador Retriever", 36, "male", "Friendly, loves fetch."),
        (riverside, "Luna", "cat", "Domestic Shorthair", 18, "female", "Calm lap cat."),
        (riverside, "Max", "dog", "German Shepherd", 60, "male", "Needs an experienced owner."),
        (riverside, "Daisy", "dog", "Beagle", 24, "female", "Curious and food motivated."),
        (riverside, "Thumper", "rabbit", "Holland Lop", 12, "male", "Gentle, litter trained."),
        (riverside, "Mochi", "cat", "Siamese", 8, "female", "Playful kitten."),
        (fullerton, "Bella", "dog", "Pit Bull Mix", 30, "female", "Sweet, great with kids."),
        (fullerton, "Oliver", "cat", "Maine Coon", 48, "male", "Big fluffy gentleman."),
        (fullerton, "Kiwi", "bird", "Cockatiel", 20, "female", "Whistles on request."),
        (fullerton, "Rocky", "dog", "Boxer", 72, "male", "Senior, very mellow."),
        (fullerton, "Pepper", "cat", "Tabby", 14, "female", "Shy at first."),
        (fullerton, "Biscuit", "dog", "Corgi", 40, "male", "Short legs, big personality."),
    ]
    animals = []
    for shelter, name, species, breed, age, sex, desc in rows:
        a = Animal(shelter_id=shelter.id, name=name, species=species, breed=breed,
                   age_months=age, sex=sex, description=desc, status="available")
        animals.append(a)
    animals[2].status = "hold"  # Max is on a medical hold
    db.session.add_all(animals)
    db.session.flush()

    today = date.today()
    for a in animals[:6]:
        db.session.add(MedicalRecord(
            animal_id=a.id, record_type="vaccination",
            description="Core vaccines (DHPP/FVRCP)",
            administered_on=today - timedelta(days=45), created_by=staff1.id,
        ))
    db.session.add(MedicalRecord(
        animal_id=animals[2].id, record_type="treatment",
        description="Hip dysplasia evaluation",
        administered_on=today - timedelta(days=7),
        notes="Rest for 2 weeks; recheck before adoption.", created_by=staff1.id,
    ))

    # Two competing applications for Buddy: exercises the approve/auto-reject path.
    for user, msg in ((adopter1, "I have a fenced yard."), (adopter2, "Active family of four.")):
        db.session.add(AdoptionApplication(
            animal_id=animals[0].id, applicant_id=user.id, applicant_name=user.full_name,
            applicant_email=user.email, applicant_phone="555-0101", message=msg,
        ))
    db.session.commit()
    return True
