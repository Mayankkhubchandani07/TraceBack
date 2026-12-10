from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.seed import seed_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    seed_database(force_reset=True)
    yield


client = TestClient(app)


def _sample_image_data_url(bg=(25, 35, 65), fg=(180, 180, 190)) -> str:
    img = Image.new("RGB", (140, 100), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([25, 20, 115, 80], fill=fg)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def test_dashboard_and_private_clue_redaction():
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    data = res.json()
    assert data["metrics"]["total_items"] == 9
    assert data["metrics"]["active_matches"] >= 3
    for item in data["items"]:
        assert "expected_answers" not in (item.get("secret_clues") or {})


def test_no_false_positive_match_and_real_pair_match():
    # Bright Red Gym Duffel must NOT falsely match Navy Laptop Sleeve or Olive Safari Backpack
    red_img = _sample_image_data_url(bg=(245, 245, 245), fg=(210, 35, 45))
    red_bag = client.post(
        "/api/items",
        json={
            "item_type": "lost",
            "title": "Red Nylon Gym Duffel",
            "category": "bags",
            "brand": "Puma",
            "color": "Red",
            "description": "Lost bright red nylon gym duffel with side shoe pocket near Sports Complex.",
            "location_name": "Sports Complex Locker Area",
            "latitude": 12.8260,
            "longitude": 77.5130,
            "event_timestamp": "2026-12-10T10:00:00Z",
            "image_data_url": red_img,
            "reporter_name": "Student A",
            "reporter_email": "studenta@campus.edu",
        },
    )
    assert red_bag.status_code == 201
    assert red_bag.json()["workflow"]["matches_created"] == []

    # Olive Safari Backpack Lost report MUST match seeded Found Olive Grey Safari Backpack (LF-F-005)
    olive_img = _sample_image_data_url(bg=(242, 244, 246), fg=(92, 102, 90))
    safari_lost = client.post(
        "/api/items",
        json={
            "item_type": "lost",
            "title": "Safari Backpack Bag",
            "category": "bags",
            "brand": "Safari",
            "color": "Olive Grey",
            "description": "Lost my olive grey Safari backpack near Central Library.",
            "location_name": "Central Library Reading Hall",
            "latitude": 12.8235,
            "longitude": 77.5109,
            "event_timestamp": "2026-12-10T10:45:00Z",
            "image_data_url": olive_img,
            "reporter_name": "Student B",
            "reporter_email": "studentb@campus.edu",
        },
    )
    assert safari_lost.status_code == 201
    matches = safari_lost.json()["workflow"]["matches_created"]
    assert len(matches) >= 1
    assert matches[0]["overall_score"] >= 75.0
    mid = matches[0]["match_id"]

    # Demo hint endpoint exposes expected answers when requested explicitly
    hint = client.get(f"/api/matches/{mid}/demo-hint")
    assert hint.status_code == 200
    assert "blue powerbank" in hint.json()["answers"]

    # Delete custom item works cleanly
    del_res = client.delete(f"/api/items/{red_bag.json()['item']['id']}")
    assert del_res.status_code == 200


def test_image_upload_matching_verification_and_recovery():
    img_url = _sample_image_data_url()
    found_res = client.post(
        "/api/items",
        json={
            "item_type": "found",
            "title": "Black Leather Key Organizer Pouch",
            "category": "keys",
            "brand": "Orbitkey",
            "color": "Black",
            "description": "Found black leather key pouch with silver carabiner near Central Library.",
            "location_name": "Central Library Reading Hall",
            "latitude": 12.8235,
            "longitude": 77.5109,
            "event_timestamp": "2026-12-10T11:20:00Z",
            "image_data_url": img_url,
            "secret_clues": [{"q": "What keychain charm is attached inside?", "a": "tiny brass compass charm"}],
            "reporter_name": "Finder One",
            "reporter_email": "finder1@campus.edu",
        },
    )
    assert found_res.status_code == 201

    lost_res = client.post(
        "/api/items",
        json={
            "item_type": "lost",
            "title": "Black Orbitkey Leather Key Pouch",
            "category": "keys",
            "brand": "Orbitkey",
            "color": "Black",
            "description": "Lost my black leather key pouch with silver carabiner at Library Reading Hall.",
            "location_name": "Central Library Reading Hall",
            "latitude": 12.8236,
            "longitude": 77.5110,
            "event_timestamp": "2026-12-10T10:45:00Z",
            "image_data_url": img_url,
            "reporter_name": "Owner One",
            "reporter_email": "owner1@campus.edu",
        },
    )
    assert lost_res.status_code == 201
    matches = lost_res.json()["workflow"]["matches_created"]
    assert len(matches) >= 1
    match_id = matches[0]["match_id"]

    bad_ver = client.post(f"/api/matches/{match_id}/verify", json={"answers": ["blue plastic tag"]})
    assert bad_ver.status_code == 200
    assert bad_ver.json()["verdict"] == "rejected"

    good_ver = client.post(f"/api/matches/{match_id}/verify", json={"answers": ["tiny brass compass"]})
    assert good_ver.status_code == 200
    assert good_ver.json()["verdict"] == "verified"
    pickup_code = good_ver.json()["recovery_handoff"]["pickup_code"]

    rec = client.post(f"/api/matches/{match_id}/recover", json={"pickup_code": pickup_code})
    assert rec.status_code == 200
    assert rec.json()["status"] == "recovered"


def test_demo_run_and_spa_serving():
    demo1 = client.post("/api/demo/run-detective")
    assert demo1.status_code == 200
    assert len(demo1.json()["matches_created"]) >= 1

    demo2 = client.post("/api/demo/run-detective")
    assert demo2.status_code == 200
    assert len(demo2.json()["matches_created"]) >= 1

    mid = demo2.json()["matches_created"][0]["match_id"]
    rej = client.post(f"/api/matches/{mid}/reject")
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"

    bad_img = client.post(
        "/api/items",
        json={
            "item_type": "lost",
            "title": "Test Broken Image",
            "category": "electronics",
            "description": "Testing invalid image upload handling.",
            "location_name": "Library",
            "latitude": 12.82,
            "longitude": 77.51,
            "event_timestamp": "2026-12-10T11:30:00Z",
            "image_data_url": "data:image/png;base64,bm90LWFuLWltYWdl",
            "reporter_name": "Tester",
            "reporter_email": "tester@campus.edu",
        },
    )
    assert bad_img.status_code == 400

    spa = client.get("/")
    assert spa.status_code == 200
    assert "TraceBack" in spa.text
