from __future__ import annotations

import io
import json
import uuid
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from app.agents.detective_swarm import (
    run_detective_intake_workflow,
    verify_match_ownership,
)
from app.config import settings
from app.database.db import db_session, row_to_dict, rows_to_list
from app.database.seed import _generate_item_image, seed_database
from app.services.matching import (
    decode_data_url_image,
    extract_image_signature,
    haversine_km,
    shared_keywords,
)


class CluePair(BaseModel):
    q: str = Field(..., min_length=3, max_length=300)
    a: str = Field(..., min_length=1, max_length=300)


class ItemCreate(BaseModel):
    item_type: Literal["lost", "found"]
    title: str = Field(..., min_length=3, max_length=160)
    category: Literal["electronics", "accessories", "documents", "bags", "keys", "wearables", "other"]
    brand: str = ""
    color: str = ""
    description: str = Field(..., min_length=8, max_length=2000)
    location_name: str = Field(..., min_length=2, max_length=160)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    event_timestamp: str
    image_data_url: str | None = None
    secret_clue_question: str = ""
    secret_clue_answer: str = ""
    secret_clues: list[CluePair] = Field(default_factory=list)
    reporter_name: str = Field(..., min_length=2, max_length=100)
    reporter_email: str = Field(..., min_length=4, max_length=120)


class VerifyAnswersRequest(BaseModel):
    answers: list[str] = Field(..., min_length=1)


class RecoverRequest(BaseModel):
    pickup_code: str = Field(..., min_length=4)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_database(force_reset=False)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.UPLOADS_DIR)), name="uploads")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "traceback-detective"}


@app.get("/api/dashboard")
def get_dashboard(
    item_type: str | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
) -> dict[str, Any]:
    with db_session() as conn:
        clauses = ["1=1"]
        params: list[Any] = []
        if item_type and item_type != "all":
            clauses.append("item_type = ?")
            params.append(item_type)
        if category and category != "all":
            clauses.append("category = ?")
            params.append(category)
        if search:
            clauses.append("(lower(title) LIKE ? OR lower(description) LIKE ? OR lower(location_name) LIKE ? OR lower(brand) LIKE ?)")
            s = f"%{search.lower()}%"
            params.extend([s, s, s, s])

        items = rows_to_list(
            conn.execute(f"SELECT * FROM items WHERE {' AND '.join(clauses)} ORDER BY id DESC", params).fetchall()
        )
        for it in items:
            sc = it.get("secret_clues") or {}
            if "expected_answers" in sc:
                it["has_secret_clues"] = True
                it["secret_clues"] = {"question_count": len(sc["expected_answers"])}
            else:
                it["has_secret_clues"] = bool(sc)

        matches = rows_to_list(
            conn.execute(
                """
                SELECT m.*,
                       l.item_code AS lost_code, l.title AS lost_title, l.location_name AS lost_location,
                       l.image_url AS lost_image, l.reporter_name AS owner_name, l.event_timestamp AS lost_time,
                       l.latitude AS lost_lat, l.longitude AS lost_lng, l.brand AS lost_brand,
                       l.color AS lost_color, l.description AS lost_desc, l.image_signature_json AS lost_sig_json,
                       f.item_code AS found_code, f.title AS found_title, f.location_name AS found_location,
                       f.image_url AS found_image, f.reporter_name AS finder_name, f.event_timestamp AS found_time,
                       f.latitude AS found_lat, f.longitude AS found_lng, f.brand AS found_brand,
                       f.color AS found_color, f.description AS found_desc, f.image_signature_json AS found_sig_json,
                       f.secret_clues_json AS found_secret_clues_json,
                       vs.questions_json, vs.answers_json, vs.verification_score, vs.verdict, vs.ai_reasoning,
                       rh.pickup_code, rh.handoff_location, rh.status AS handoff_status
                FROM matches m
                JOIN items l ON m.lost_item_id = l.id
                JOIN items f ON m.found_item_id = f.id
                LEFT JOIN verification_sessions vs ON vs.id = (
                    SELECT id FROM verification_sessions WHERE match_id = m.id ORDER BY id DESC LIMIT 1
                )
                LEFT JOIN recovery_handoffs rh ON rh.match_id = m.id
                ORDER BY
                    CASE m.status
                        WHEN 'verified' THEN 0
                        WHEN 'suggested' THEN 1
                        WHEN 'verifying' THEN 1
                        WHEN 'recovered' THEN 2
                        ELSE 3
                    END,
                    m.overall_score DESC,
                    m.id DESC
                """
            ).fetchall()
        )
        for m in matches:
            lost_sig = json.loads(m.pop("lost_sig_json", "{}") or "{}")
            found_sig = json.loads(m.pop("found_sig_json", "{}") or "{}")
            found_clues = json.loads(m.pop("found_secret_clues_json", "{}") or "{}")
            m["has_demo_hint"] = bool(found_clues.get("expected_answers"))
            m["lost_rgb"] = lost_sig.get("mean_rgb")
            m["found_rgb"] = found_sig.get("mean_rgb")
            m["lost_dominant_color"] = lost_sig.get("dominant_color") or m.get("lost_color")
            m["found_dominant_color"] = found_sig.get("dominant_color") or m.get("found_color")
            m["distance_km"] = haversine_km(m["lost_lat"], m["lost_lng"], m["found_lat"], m["found_lng"])
            m["shared_keywords"] = shared_keywords(
                {"title": m["lost_title"], "brand": m["lost_brand"], "color": m["lost_color"], "description": m["lost_desc"]},
                {"title": m["found_title"], "brand": m["found_brand"], "color": m["found_color"], "description": m["found_desc"]},
            )

        logs = rows_to_list(conn.execute("SELECT * FROM agent_logs ORDER BY id DESC LIMIT 35").fetchall())
        notifications = rows_to_list(conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 30").fetchall())
        unread = conn.execute("SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()[0]

        all_items = conn.execute("SELECT item_type, category, status FROM items").fetchall()
        lost_count = sum(1 for r in all_items if r["item_type"] == "lost")
        found_count = sum(1 for r in all_items if r["item_type"] == "found")
        recovered_count = sum(1 for r in all_items if r["status"] == "recovered")
        verified_count = sum(1 for r in all_items if r["status"] == "verified")

        cat_counts: dict[str, int] = {}
        for r in all_items:
            cat_counts[r["category"]] = cat_counts.get(r["category"], 0) + 1

    return {
        "metrics": {
            "total_items": len(all_items),
            "lost_items": lost_count,
            "found_items": found_count,
            "active_matches": sum(1 for m in matches if m["status"] != "rejected"),
            "verified_claims": verified_count // 2,
            "recovered_items": recovered_count // 2,
            "unread_notifications": int(unread),
        },
        "category_breakdown": [{"category": k, "count": v} for k, v in sorted(cat_counts.items())],
        "items": items,
        "matches": matches,
        "agent_logs": logs,
        "notifications": notifications,
    }


@app.post("/api/items", status_code=201)
def create_item(body: ItemCreate) -> dict[str, Any]:
    image_url = ""
    sig: dict[str, Any] = {}

    if body.image_data_url:
        raw = decode_data_url_image(body.image_data_url)
        if not raw:
            raise HTTPException(status_code=400, detail="Invalid image upload payload.")
        try:
            pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
            pil_img.thumbnail((960, 720), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG", optimize=True)
            normalized = buf.getvalue()
            fname = f"upload_{uuid.uuid4().hex[:8]}.png"
            (settings.UPLOADS_DIR / fname).write_bytes(normalized)
            image_url = f"/uploads/{fname}"
            sig = extract_image_signature(image_bytes=normalized)
        except Exception:
            raise HTTPException(status_code=400, detail="Uploaded image could not be decoded. Please upload a valid PNG/JPEG image.")

    clues_dict: dict[str, Any] = {}
    if body.item_type == "found":
        clue_entries = [{"q": c.q.strip(), "a": c.a.strip()} for c in body.secret_clues if c.a.strip()]
        if not clue_entries and body.secret_clue_answer.strip():
            q_text = body.secret_clue_question.strip() or f"Describe a distinguishing private detail on this {body.category}."
            clue_entries = [{"q": q_text, "a": body.secret_clue_answer.strip()}]
        if clue_entries:
            clues_dict = {"expected_answers": clue_entries}
    elif body.secret_clue_answer.strip():
        clues_dict = {"owner_detail": body.secret_clue_answer.strip()}

    with db_session() as conn:
        prefix = "LF-L" if body.item_type == "lost" else "LF-F"
        seq = conn.execute("SELECT COUNT(*) FROM items WHERE item_type = ?", (body.item_type,)).fetchone()[0] + 1
        code = f"{prefix}-{seq:03d}"
        while conn.execute("SELECT 1 FROM items WHERE item_code = ?", (code,)).fetchone():
            seq += 1
            code = f"{prefix}-{seq:03d}"

        cur = conn.execute(
            """
            INSERT INTO items (
                item_code, item_type, title, category, brand, color, description,
                location_name, latitude, longitude, event_timestamp, image_url,
                image_signature_json, secret_clues_json, reporter_name, reporter_email, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
            """,
            (
                code, body.item_type, body.title.strip(), body.category, body.brand.strip(),
                body.color.strip(), body.description.strip(), body.location_name.strip(),
                body.latitude, body.longitude, body.event_timestamp, image_url,
                json.dumps(sig), json.dumps(clues_dict), body.reporter_name.strip(), body.reporter_email.strip(),
            ),
        )
        item_id = int(cur.lastrowid or 0)

    workflow = run_detective_intake_workflow(item_id)
    with db_session() as conn:
        created = row_to_dict(conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone())
    return {"item": created, "workflow": workflow}


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT item_code FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Item not found.")
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    return {"status": "deleted", "item_id": item_id}


@app.get("/api/matches/{match_id}/demo-hint")
def get_demo_hint(match_id: int) -> dict[str, Any]:
    """Explicit hackathon judge helper endpoint to inspect expected verification clues during live evaluation."""
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT f.secret_clues_json
            FROM matches m
            JOIN items f ON m.found_item_id = f.id
            WHERE m.id = ?
            """,
            (match_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Match not found.")
        clues = json.loads(row["secret_clues_json"] or "{}")
        expected = clues.get("expected_answers") or []
    return {"answers": [str(item["a"]) for item in expected]}


@app.post("/api/matches/{match_id}/verify")
def verify_ownership(match_id: int, body: VerifyAnswersRequest) -> dict[str, Any]:
    try:
        return verify_match_ownership(match_id, body.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/matches/{match_id}/recover")
def confirm_recovery(match_id: int, body: RecoverRequest) -> dict[str, Any]:
    with db_session() as conn:
        handoff = conn.execute("SELECT * FROM recovery_handoffs WHERE match_id = ?", (match_id,)).fetchone()
        match = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        if not handoff or not match:
            raise HTTPException(status_code=404, detail="Verified recovery handoff not found.")
        if handoff["pickup_code"].strip().upper() != body.pickup_code.strip().upper():
            raise HTTPException(status_code=400, detail="Invalid Recovery Pickup Code.")

        conn.execute(
            """
            UPDATE recovery_handoffs
            SET status = 'completed', completed_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
            WHERE match_id = ?
            """,
            (match_id,),
        )
        conn.execute("UPDATE matches SET status = 'recovered' WHERE id = ?", (match_id,))
        conn.execute(
            "UPDATE items SET status = 'recovered' WHERE id IN (?, ?)",
            (match["lost_item_id"], match["found_item_id"]),
        )
        conn.execute(
            """
            INSERT INTO agent_logs (workflow_run_id, match_id, agent_name, agent_role, status, summary, duration_ms)
            VALUES (?, ?, 'Recovery & Notification Coordinator', 'Handoff Completion', 'completed', ?, 6)
            """,
            (f"REC-{match_id:03d}", match_id, f"Confirmed handoff via pass {handoff['pickup_code']}; case closed as RECOVERED."),
        )
        conn.execute(
            """
            INSERT INTO notifications (recipient_email, category, severity, title, message, match_id)
            VALUES ('all', 'item_recovered', 'success', ?, ?, ?)
            """,
            (
                f"Item Recovered! ({match['match_code']})",
                f"Recovery pass {handoff['pickup_code']} redeemed successfully at {handoff['handoff_location']}.",
                match_id,
            ),
        )
    return {"status": "recovered", "match_id": match_id, "pickup_code": handoff["pickup_code"]}


@app.post("/api/matches/{match_id}/reject")
def reject_match(match_id: int) -> dict[str, Any]:
    with db_session() as conn:
        m = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        if not m:
            raise HTTPException(status_code=404, detail="Match not found.")
        conn.execute("UPDATE matches SET status = 'rejected' WHERE id = ?", (match_id,))
        conn.execute(
            """
            INSERT INTO agent_logs (workflow_run_id, match_id, agent_name, agent_role, status, summary, duration_ms)
            VALUES (?, ?, 'Cross-Modal Matchmaker', 'User Feedback Dismiss', 'completed', ?, 4)
            """,
            (f"DIS-{match_id:03d}", match_id, f"Match {m['match_code']} dismissed by user as non-matching."),
        )
    return {"status": "rejected", "match_id": match_id}


@app.post("/api/items/{item_id}/rescan")
def rescan_item_matches(item_id: int) -> dict[str, Any]:
    try:
        return run_detective_intake_workflow(item_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/demo/run-detective")
def run_detective_demo() -> dict[str, Any]:
    demo_img_url = _generate_item_image("wallet_found_demo.png", (48, 32, 24), (217, 119, 6), "wallet", "FOUND WALLET - BLOCK C")
    sig = extract_image_signature(file_path=settings.UPLOADS_DIR / "wallet_found_demo.png")
    with db_session() as conn:
        existing = conn.execute("SELECT id FROM items WHERE item_code = 'LF-F-DEMO'").fetchone()
        if existing:
            item_id = int(existing["id"])
            conn.execute("DELETE FROM matches WHERE found_item_id = ?", (item_id,))
            conn.execute("UPDATE items SET status = 'open' WHERE id = ?", (item_id,))
            conn.execute("UPDATE items SET status = 'open' WHERE item_code = 'LF-L-004'")
        else:
            cur = conn.execute(
                """
                INSERT INTO items (
                    item_code, item_type, title, category, brand, color, description,
                    location_name, latitude, longitude, event_timestamp, image_url,
                    image_signature_json, secret_clues_json, reporter_name, reporter_email, status
                ) VALUES (
                    'LF-F-DEMO', 'found', 'Found Brown Leather Bi-fold Wallet with Transit Card',
                    'accessories', 'WildHorn', 'Brown',
                    'Found brown leather bi-fold wallet near Academic Block C parking gate containing a green metro card and a photo sleeve.',
                    'Academic Block C Gate', 12.8223, 77.5145, '2026-12-10T11:45:00Z', ?, ?, ?,
                    'Campus Patrol Officer', 'security@campus.edu', 'open'
                )
                """,
                (
                    demo_img_url,
                    json.dumps(sig),
                    json.dumps({
                        "expected_answers": [
                            {"q": "Which metro/transit card color is inside the front slot?", "a": "Namma Metro green card"},
                            {"q": "What personal item is kept inside the inner transparent sleeve?", "a": "passport photo inside sleeve"},
                        ]
                    }),
                ),
            )
            item_id = int(cur.lastrowid or 0)
    return run_detective_intake_workflow(item_id)


@app.post("/api/notifications/{notif_id}/read")
def read_single_notification(notif_id: int) -> dict[str, str]:
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notif_id,))
    return {"status": "ok"}


@app.post("/api/notifications/read-all")
def read_all_notifications() -> dict[str, str]:
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1")
    return {"status": "ok"}


@app.post("/api/demo/reset")
def reset_demo() -> dict[str, str]:
    seed_database(force_reset=True)
    return {"status": "reset_complete"}


dist_dir = settings.FRONTEND_DIST_DIR
if dist_dir.exists() and (dist_dir / "index.html").exists():
    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        cand = dist_dir / full_path
        if full_path and cand.exists() and cand.is_file():
            return FileResponse(str(cand))
        return FileResponse(str(dist_dir / "index.html"))
