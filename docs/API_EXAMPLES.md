# PawTrack API: example requests

```bash
BASE=http://127.0.0.1:5000/api/v1
J='Content-Type: application/json'

# Tokens for the seeded demo accounts (password: Password123!)
login() { curl -s -X POST $BASE/auth/login -H "$J" -d "{\"email\":\"$1\",\"password\":\"Password123!\"}" \
          | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])"; }
ADMIN=$(login admin@pawtrack.test)
STAFF=$(login staff1@pawtrack.test)
STAFF2=$(login staff2@pawtrack.test)
ADOPTER=$(login adopter1@pawtrack.test)
```

## Health
```bash
curl $BASE/health
```

## Auth
```bash
curl -X POST $BASE/auth/register -H "$J" \
  -d '{"email":"jane@example.com","password":"correct-horse-1","full_name":"Jane Doe"}'
curl -X POST $BASE/auth/login -H "$J" -d '{"email":"jane@example.com","password":"correct-horse-1"}'
curl $BASE/auth/me -H "Authorization: Bearer $ADOPTER"
```

## Users (admin)
```bash
curl "$BASE/users?page=1&per_page=10" -H "Authorization: Bearer $ADMIN"
curl -X PATCH $BASE/users/4 -H "$J" -H "Authorization: Bearer $ADMIN" \
  -d '{"role":"staff","shelter_id":1}'
```

## Shelters
```bash
curl $BASE/shelters
curl $BASE/shelters/1
curl -X POST $BASE/shelters -H "$J" -H "Authorization: Bearer $ADMIN" \
  -d '{"name":"Anaheim Paws","city":"Anaheim","phone":"714-555-0123"}'
curl -X PATCH $BASE/shelters/1 -H "$J" -H "Authorization: Bearer $STAFF" -d '{"phone":"951-555-0111"}'
curl -X DELETE $BASE/shelters/3 -H "Authorization: Bearer $ADMIN"      # 409 if it has animals/staff
```

## Animals (public browse, staff manage)
```bash
curl "$BASE/animals?species=dog&status=available&sort=-created_at&page=1&per_page=5"
curl "$BASE/animals?shelter_id=1&q=lab&min_age_months=12&max_age_months=60"
curl -i $BASE/animals/1                      # note the X-Cache: MISS then HIT header
curl -X POST $BASE/animals -H "$J" -H "Authorization: Bearer $STAFF" \
  -d '{"name":"Nova","species":"dog","breed":"Husky","age_months":18,"sex":"female","description":"Energetic"}'
curl -X PATCH $BASE/animals/1 -H "$J" -H "Authorization: Bearer $STAFF" -d '{"status":"hold"}'
curl -X PUT   $BASE/animals/1 -H "$J" -H "Authorization: Bearer $STAFF" \
  -d '{"name":"Buddy","species":"dog","age_months":37}'
curl -X DELETE $BASE/animals/12 -H "Authorization: Bearer $STAFF2"
```

## Medical records (staff of the animal's shelter / admin)
```bash
curl $BASE/animals/1/medical-records -H "Authorization: Bearer $STAFF"
curl -X POST $BASE/animals/1/medical-records -H "$J" -H "Authorization: Bearer $STAFF" \
  -d '{"record_type":"vaccination","description":"Rabies","administered_on":"2026-11-01","notes":"Booster due 2027"}'
curl $BASE/medical-records/1 -H "Authorization: Bearer $STAFF"
curl -X PATCH $BASE/medical-records/1 -H "$J" -H "Authorization: Bearer $STAFF" -d '{"notes":"Updated"}'
curl -X DELETE $BASE/medical-records/1 -H "Authorization: Bearer $STAFF"
```

## Adoption applications
```bash
# Apply (any logged-in user)
curl -X POST $BASE/applications -H "$J" -H "Authorization: Bearer $ADOPTER" \
  -d '{"animal_id":4,"applicant_phone":"555-0102","message":"Experienced beagle owner"}'
curl "$BASE/applications?status=pending" -H "Authorization: Bearer $ADOPTER"   # own applications
curl "$BASE/applications?animal_id=1"    -H "Authorization: Bearer $STAFF"     # shelter's applications
curl $BASE/applications/1 -H "Authorization: Bearer $ADOPTER"
curl -X PATCH $BASE/applications/3 -H "$J" -H "Authorization: Bearer $ADOPTER" -d '{"message":"Updated note"}'
curl -X DELETE $BASE/applications/3 -H "Authorization: Bearer $ADOPTER"       # withdraw (pending only)

# Staff decisions (atomic)
curl -X POST $BASE/applications/1/approve -H "$J" -H "Authorization: Bearer $STAFF" \
  -d '{"decision_note":"Great fit"}'      # animal -> adopted; application 2 auto-rejected
curl -X POST $BASE/applications/2/reject  -H "Authorization: Bearer $STAFF"
```

## Failure demos (for the live presentation)
```bash
curl -i $BASE/animals -X POST -H "$J" -d '{}'                                   # 401
curl -i $BASE/animals -X POST -H "$J" -H "Authorization: Bearer $ADOPTER" -d '{}'  # 403
curl -i $BASE/animals -X POST -H "$J" -H "Authorization: Bearer $STAFF" -d '{"name":"","species":"x"}'  # 422
curl -i -X POST $BASE/applications/2/approve -H "Authorization: Bearer $STAFF"  # 409 after #1 approved
```
