from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

from app.config import settings
from app.database.db import db_session, init_schema
from app.services.matching import extract_image_signature, score_candidate_pair


def _generate_item_image(filename: str, bg_rgb: tuple[int, int, int], accent_rgb: tuple[int, int, int], shape: str, label: str) -> str:
    path = settings.UPLOADS_DIR / filename
    img = Image.new("RGB", (480, 320), (16, 22, 38))
    draw = ImageDraw.Draw(img)

    # Subtle studio card frame
    draw.rounded_rectangle([24, 24, 456, 296], radius=22, fill=bg_rgb, outline=accent_rgb, width=4)

    if shape == "headphones":
        draw.arc([155, 65, 325, 220], start=180, end=360, fill=accent_rgb, width=16)
        draw.rounded_rectangle([138, 145, 182, 232], radius=18, fill=(24, 28, 36), outline=accent_rgb, width=3)
        draw.rounded_rectangle([298, 145, 342, 232], radius=18, fill=(24, 28, 36), outline=accent_rgb, width=3)
        draw.ellipse([315, 178, 330, 193], fill=(34, 211, 238))
    elif shape == "laptop_bag":
        draw.rounded_rectangle([110, 95, 370, 235], radius=18, fill=(30, 58, 110), outline=accent_rgb, width=4)
        draw.rectangle([110, 148, 370, 158], fill=accent_rgb)
        draw.rounded_rectangle([195, 75, 285, 102], radius=8, outline=accent_rgb, width=4)
    elif shape == "watch":
        draw.rectangle([218, 58, 262, 262], fill=(95, 105, 120))
        draw.rounded_rectangle([196, 108, 284, 212], radius=20, fill=(220, 226, 234), outline=accent_rgb, width=4)
        draw.rounded_rectangle([206, 118, 274, 202], radius=14, fill=(14, 18, 28))
    elif shape == "wallet":
        draw.rounded_rectangle([135, 102, 345, 225], radius=16, fill=(115, 68, 38), outline=(210, 150, 90), width=4)
        draw.rectangle([265, 146, 350, 180], fill=(145, 88, 52), outline=(210, 150, 90), width=2)
    elif shape == "backpack":
        # White studio backdrop with olive-grey backpack & black lower base
        draw.rectangle([24, 24, 456, 296], fill=(242, 244, 246), outline=accent_rgb, width=3)
        draw.rounded_rectangle([162, 54, 318, 255], radius=34, fill=(92, 102, 90), outline=(40, 44, 42), width=3)
        draw.rounded_rectangle([162, 188, 318, 255], radius=18, fill=(36, 40, 42))
        draw.rectangle([258, 96, 272, 168], fill=(38, 42, 44))
    else:
        draw.rounded_rectangle([198, 76, 282, 245], radius=18, fill=(180, 195, 210), outline=accent_rgb, width=4)
        draw.rectangle([212, 62, 268, 82], fill=(40, 48, 62))

    draw.text((40, 262), label, fill=(235, 242, 252))
    img.save(path, format="PNG")
    return f"/uploads/{filename}"


def seed_database(force_reset: bool = False, db_path: Path | None = None) -> dict:
    init_schema(db_path)
    with db_session(db_path) as conn:
        if force_reset:
            for tbl in [
                "notifications", "agent_logs", "recovery_handoffs",
                "verification_sessions", "matches", "items", "users"
            ]:
                conn.execute(f"DELETE FROM {tbl}")
            conn.execute("DELETE FROM sqlite_sequence")

        if conn.execute("SELECT COUNT(*) FROM items").fetchone()[0] > 0 and not force_reset:
            return {"status": "already_seeded"}

        users = [
            ("aarav.owner@campus.edu", "Aarav Verma", "owner", "+91-98111-10001"),
            ("meera.finder@campus.edu", "Meera Nair", "finder", "+91-98111-10002"),
            ("security@campus.edu", "Detective Desk (Campus Security)", "coordinator", "+91-98111-10000"),
        ]
        conn.executemany(
            "INSERT INTO users (email, full_name, role, phone) VALUES (?, ?, ?, ?)",
            users,
        )

        # Generate real PNG images for seeded items
        img_hp_lost = _generate_item_image("hp_lost.png", (24, 30, 48), (120, 140, 175), "headphones", "SONY WH-1000XM5 (REFERENCE)")
        img_hp_found = _generate_item_image("hp_found.png", (28, 34, 52), (130, 150, 185), "headphones", "FOUND HEADPHONES - LIBRARY")
        img_bag_lost = _generate_item_image("bag_lost.png", (20, 38, 74), (56, 189, 248), "laptop_bag", "NAVY XPS SLEEVE + CHARGER")
        img_bag_found = _generate_item_image("bag_found.png", (22, 42, 80), (68, 195, 250), "laptop_bag", "FOUND BLUE LAPTOP CASE")
        img_watch_lost = _generate_item_image("watch_lost.png", (32, 40, 56), (203, 213, 225), "watch", "SILVER SMARTWATCH")
        img_watch_found = _generate_item_image("watch_found.png", (36, 44, 60), (190, 200, 215), "watch", "FOUND GREY STRAP WATCH")
        img_wallet = _generate_item_image("wallet_lost.png", (46, 30, 22), (217, 119, 6), "wallet", "BROWN LEATHER WALLET")
        img_flask = _generate_item_image("flask_found.png", (24, 42, 54), (16, 185, 129), "flask", "STEEL INSULATED FLASK")
        img_safari_found = _generate_item_image("safari_found.png", (242, 244, 246), (92, 102, 90), "backpack", "FOUND SAFARI BACKPACK")

        items_seed = [
            (
                "LF-L-001", "lost", "Matte Black Sony WH-1000XM5 Wireless Headphones", "electronics",
                "Sony", "Black",
                "Lost matte black Sony WH-1000XM5 noise-cancelling headphones inside a dark grey fabric zip case at Central Library Reading Hall.",
                "Central Library Reading Hall (2nd Floor)", 12.8234, 77.5108,
                "2026-12-10T09:15:00Z", img_hp_lost,
                json.dumps({"sticker": "cyan wave sticker on right earcup", "pouch": "mesh pocket has braided aux cable", "mark": "scratch near USB-C port"}),
                "Aarav Verma", "aarav.owner@campus.edu", "match_found",
            ),
            (
                "LF-F-001", "found", "Black Wireless Over-Ear Headphones in Grey Zip Case", "electronics",
                "Sony", "Matte Black",
                "Found black over-ear wireless headphones left on study desk B-14 at Central Library 2nd floor. Has a distinct sticker on one earcup and cable in zip pouch.",
                "Central Library Desk B-14", 12.8239, 77.5112,
                "2026-12-10T10:05:00Z", img_hp_found,
                json.dumps({
                    "expected_answers": [
                        {"q": "Is there any sticker or decal on the headphones, and which side?", "a": "cyan wave sticker on right earcup"},
                        {"q": "What item is inside the inner mesh pouch of the case?", "a": "braided aux cable"},
                        {"q": "Describe any scuff or scratch near the ports.", "a": "scratch near USB-C port"}
                    ]
                }),
                "Meera Nair", "meera.finder@campus.edu", "match_found",
            ),
            (
                "LF-L-002", "lost", "Navy Blue Dell XPS 14 Padded Laptop Sleeve & Type-C Charger", "bags",
                "Dell", "Navy Blue",
                "Misplaced navy blue padded laptop sleeve containing a 65W USB-C power adapter and wireless mouse near Main Auditorium Entrance.",
                "Main Auditorium Gate", 12.8212, 77.5085,
                "2026-12-10T08:30:00Z", img_bag_lost,
                json.dumps({"mouse": "Logitech pebble white mouse", "tag": "red luggage tag inside zipper"}),
                "Riya Kulkarni", "riya.k@campus.edu", "match_found",
            ),
            (
                "LF-F-002", "found", "Blue Padded Laptop Sleeve with 65W Type-C Adapter", "bags",
                "Dell", "Blue",
                "Turned in at Auditorium Lobby security desk: navy blue padded laptop case with USB-C charger and a small white mouse inside side pocket.",
                "Main Auditorium Lobby Desk", 12.8216, 77.5089,
                "2026-12-10T09:40:00Z", img_bag_found,
                json.dumps({
                    "expected_answers": [
                        {"q": "What brand/color mouse is inside the side pocket?", "a": "Logitech pebble white mouse"},
                        {"q": "What tag or ribbon is tucked inside the main zipper?", "a": "red luggage tag inside zipper"}
                    ]
                }),
                "Karthik Rao", "karthik.r@campus.edu", "match_found",
            ),
            (
                "LF-L-003", "lost", "Silver Apple Watch Series 9 with Grey Sports Loop", "wearables",
                "Apple", "Silver",
                "Dropped silver smartwatch (41mm) with grey nylon sports loop near Basketball Court & Sports Complex lockers.",
                "Sports Complex Locker Area", 12.8260, 77.5130,
                "2026-12-09T17:45:00Z", img_watch_lost,
                json.dumps({"wallpaper": "astronaut watch face", "engraving": "initials A.S. on back"}),
                "Ananya Sen", "ananya.s@campus.edu", "open",
            ),
            (
                "LF-F-003", "found", "Silver Smartwatch with Grey Fabric Strap", "wearables",
                "Apple", "Silver Grey",
                "Found silver smartwatch on bench outside Student Cafeteria Courtyard. Strap is grey fabric; screen locked.",
                "Student Cafeteria Courtyard", 12.8246, 77.5119,
                "2026-12-10T08:10:00Z", img_watch_found,
                json.dumps({
                    "expected_answers": [
                        {"q": "What watch face or wallpaper appears when you wake the screen?", "a": "astronaut watch face"},
                        {"q": "Are there any initials or engraving on the rear sensor?", "a": "initials A.S. on back"}
                    ]
                }),
                "Devansh Patel", "devansh.p@campus.edu", "open",
            ),
            (
                "LF-L-004", "lost", "Brown Leather Bi-fold Wallet with Metro Card", "accessories",
                "WildHorn", "Brown",
                "Lost brown leather bi-fold wallet containing college transit smartcard near Academic Block C parking.",
                "Academic Block C Parking", 12.8220, 77.5142,
                "2026-12-10T11:00:00Z", img_wallet,
                json.dumps({"card": "Namma Metro green card", "photo": "passport photo inside sleeve"}),
                "Siddharth Joshi", "sid.j@campus.edu", "open",
            ),
            (
                "LF-F-004", "found", "Stainless Steel Insulated Water Flask (750ml)", "other",
                "Milton", "Silver",
                "Found silver stainless steel water bottle with green silicon grip ring in Lecture Hall 204.",
                "Academic Block B — Hall 204", 12.8228, 77.5096,
                "2026-12-10T10:30:00Z", img_flask,
                json.dumps({"expected_answers": [{"q": "What color is the grip ring?", "a": "green silicon grip ring"}]}),
                "Meera Nair", "meera.finder@campus.edu", "open",
            ),
            (
                "LF-F-005", "found", "Found Olive Grey Safari Backpack with Black Base", "bags",
                "Safari", "Olive Grey",
                "Found olive grey Safari backpack with black lower compartment and vertical front zip pocket near Central Library Reading Hall.",
                "Central Library Reading Hall", 12.8236, 77.5110,
                "2026-12-10T11:10:00Z", img_safari_found,
                json.dumps({
                    "expected_answers": [
                        {"q": "What item is inside the front vertical zip pocket?", "a": "blue powerbank"},
                        {"q": "What notebook or book cover color is inside the main compartment?", "a": "spiral orange notebook"},
                    ]
                }),
                "Campus Patrol Officer", "security@campus.edu", "open",
            ),
        ]

        for row in items_seed:
            code, itype, title, cat, brand, color, desc, loc, lat, lng, ts, img_url, clues, r_name, r_email, st = row
            fname = img_url.split("/")[-1]
            sig = extract_image_signature(file_path=settings.UPLOADS_DIR / fname)
            conn.execute(
                """
                INSERT INTO items (
                    item_code, item_type, title, category, brand, color, description,
                    location_name, latitude, longitude, event_timestamp, image_url,
                    image_signature_json, secret_clues_json, reporter_name, reporter_email, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (code, itype, title, cat, brand, color, desc, loc, lat, lng, ts, img_url, json.dumps(sig), clues, r_name, r_email, st),
            )

        # Compute real initial candidate matches between seeded pairs
        lost_items = conn.execute("SELECT * FROM items WHERE item_type = 'lost'").fetchall()
        found_items = conn.execute("SELECT * FROM items WHERE item_type = 'found'").fetchall()
        match_seq = 1
        for li in lost_items:
            ld = dict(li)
            ld["image_signature"] = json.loads(ld["image_signature_json"])
            for fi in found_items:
                fd = dict(fi)
                fd["image_signature"] = json.loads(fd["image_signature_json"])
                if ld["category"] != fd["category"]:
                    continue
                scores = score_candidate_pair(ld, fd)
                if scores["overall_score"] >= 50.0:
                    mcode = f"MCH-{match_seq:03d}"
                    match_seq += 1
                    cur = conn.execute(
                        """
                        INSERT INTO matches (
                            match_code, lost_item_id, found_item_id, image_similarity,
                            text_similarity, location_score, timestamp_score, overall_score,
                            status, explanation
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'suggested', ?)
                        """,
                        (
                            mcode, ld["id"], fd["id"], scores["image_similarity"],
                            scores["text_similarity"], scores["location_score"],
                            scores["timestamp_score"], scores["overall_score"],
                            scores["explanation"],
                        ),
                    )
                    mid = int(cur.lastrowid or 0)
                    # Pre-create verification questions for top match MCH-001
                    clues = json.loads(fd["secret_clues_json"] or "{}")
                    qs = clues.get("expected_answers") or []
                    if qs:
                        conn.execute(
                            """
                            INSERT INTO verification_sessions (match_id, questions_json, verdict)
                            VALUES (?, ?, 'pending')
                            """,
                            (mid, json.dumps([item["q"] for item in qs])),
                        )
                    conn.execute(
                        """
                        INSERT INTO notifications (recipient_email, category, severity, title, message, match_id)
                        VALUES (?, 'match_detected', 'high', ?, ?, ?)
                        """,
                        (
                            ld["reporter_email"],
                            f"Potential Match {mcode} ({scores['overall_score']}%)",
                            f"AI Detective matched '{ld['title']}' with '{fd['title']}' near {fd['location_name']}. Verify ownership to claim.",
                            mid,
                        ),
                    )

        conn.execute(
            """
            INSERT INTO agent_logs (workflow_run_id, item_id, match_id, agent_name, agent_role, status, summary, duration_ms)
            VALUES
              ('RUN-INIT-01', 1, 1, 'Intake & Vision Analyst', 'Feature & Image Hash Extractor', 'completed', 'Extracted 8x8 perceptual hash & RGB histogram for LF-L-001.', 18),
              ('RUN-INIT-01', 1, 1, 'Cross-Modal Matchmaker', 'Image + Text + Geo + Time Scorer', 'completed', 'Matched LF-L-001 <-> LF-F-001 with multi-modal confidence.', 24),
              ('RUN-INIT-01', 1, 1, 'Verification Interrogator', 'Ownership Challenge Generator', 'waiting_user', 'Generated 3 non-leading verification questions from finder hidden clues.', 14)
            """
        )

    return {"status": "seeded"}
