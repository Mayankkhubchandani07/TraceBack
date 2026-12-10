from __future__ import annotations

import json
import re
import secrets
import time
import uuid
from datetime import datetime, timezone
from typing import Any, TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.database.db import db_session
from app.services.matching import (
    decode_data_url_image,
    extract_image_signature,
    score_candidate_pair,
)


class DetectiveState(TypedDict, total=False):
    workflow_run_id: str
    item_id: int
    item: dict[str, Any]
    image_signature: dict[str, Any]
    matches_created: list[dict[str, Any]]
    questions_generated: int


def _log_agent(
    *,
    run_id: str,
    item_id: int | None,
    match_id: int | None,
    agent_name: str,
    agent_role: str,
    status: str,
    summary: str,
    details: dict[str, Any],
    duration_ms: int,
) -> None:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO agent_logs (
                workflow_run_id, item_id, match_id, agent_name, agent_role,
                status, summary, details_json, duration_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (run_id, item_id, match_id, agent_name, agent_role, status, summary, json.dumps(details), duration_ms),
        )


def _notify(recipient: str, category: str, severity: str, title: str, message: str, match_id: int | None = None) -> None:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO notifications (recipient_email, category, severity, title, message, match_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (recipient, category, severity, title, message, match_id),
        )


def node_intake_vision(state: DetectiveState) -> DetectiveState:
    t0 = time.perf_counter()
    item = state["item"]
    sig = item.get("image_signature") or {}
    if not sig and item.get("image_url", "").startswith("/uploads/"):
        fname = item["image_url"].split("/")[-1]
        sig = extract_image_signature(file_path=settings.UPLOADS_DIR / fname)
        with db_session() as conn:
            conn.execute(
                "UPDATE items SET image_signature_json = ? WHERE id = ?",
                (json.dumps(sig), item["id"]),
            )

    has_img = bool(sig.get("ahash"))
    _log_agent(
        run_id=state["workflow_run_id"],
        item_id=item["id"],
        match_id=None,
        agent_name="Intake & Vision Analyst",
        agent_role="Feature & Image Hash Extractor",
        status="completed",
        summary=(
            f"Extracted 8x8 perceptual aHash & RGB histogram for {item['item_code']} ({item['category']})."
            if has_img
            else f"Indexed metadata attributes ({item['category']}, {item.get('color') or 'no color'}) for {item['item_code']}."
        ),
        details={"has_image_signature": has_img, "mean_rgb": sig.get("mean_rgb")},
        duration_ms=max(8, int((time.perf_counter() - t0) * 1000)),
    )
    return {"image_signature": sig}


def node_cross_modal_matchmaker(state: DetectiveState) -> DetectiveState:
    t0 = time.perf_counter()
    item = dict(state["item"])
    item["image_signature"] = state.get("image_signature") or item.get("image_signature") or {}
    opposite = "found" if item["item_type"] == "lost" else "lost"

    with db_session() as conn:
        candidates = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM items WHERE item_type = ? AND status NOT IN ('recovered', 'closed')",
                (opposite,),
            ).fetchall()
        ]

    created: list[dict[str, Any]] = []
    for cand in candidates:
        cand["image_signature"] = json.loads(cand.get("image_signature_json") or "{}")
        lost_item = item if item["item_type"] == "lost" else cand
        found_item = cand if item["item_type"] == "lost" else item

        # Enforce true multi-modal evidence: prevent false positives driven solely by same campus/day
        scores = score_candidate_pair(lost_item, found_item)
        if scores["overall_score"] < 58.0:
            continue
        if scores["image_similarity"] < 45.0 and scores["text_similarity"] < 48.0:
            continue
        if lost_item["category"] != found_item["category"] and scores["overall_score"] < 66.0:
            continue

        with db_session() as conn:
            exists = conn.execute(
                "SELECT id FROM matches WHERE lost_item_id = ? AND found_item_id = ?",
                (lost_item["id"], found_item["id"]),
            ).fetchone()
            if exists:
                continue

            seq = conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0] + 1
            mcode = f"MCH-{seq:03d}"
            while conn.execute("SELECT 1 FROM matches WHERE match_code = ?", (mcode,)).fetchone():
                seq += 1
                mcode = f"MCH-{seq:03d}"

            cur = conn.execute(
                """
                INSERT INTO matches (
                    match_code, lost_item_id, found_item_id, image_similarity,
                    text_similarity, location_score, timestamp_score, overall_score,
                    status, explanation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'suggested', ?)
                """,
                (
                    mcode,
                    lost_item["id"],
                    found_item["id"],
                    scores["image_similarity"],
                    scores["text_similarity"],
                    scores["location_score"],
                    scores["timestamp_score"],
                    scores["overall_score"],
                    scores["explanation"],
                ),
            )
            mid = int(cur.lastrowid or 0)
            conn.execute(
                "UPDATE items SET status = 'match_found' WHERE id IN (?, ?) AND status = 'open'",
                (lost_item["id"], found_item["id"]),
            )
            created.append({
                "match_id": mid,
                "match_code": mcode,
                "lost_item": lost_item,
                "found_item": found_item,
                "scores": scores,
            })

    _log_agent(
        run_id=state["workflow_run_id"],
        item_id=item["id"],
        match_id=created[0]["match_id"] if created else None,
        agent_name="Cross-Modal Matchmaker",
        agent_role="Image + Text + Geo + Time Scorer",
        status="completed",
        summary=(
            f"Evaluated {len(candidates)} {opposite} item(s); identified {len(created)} candidate match(es)."
        ),
        details={
            "matches": [
                {"match_code": c["match_code"], "overall_score": c["scores"]["overall_score"]}
                for c in created
            ]
        },
        duration_ms=max(10, int((time.perf_counter() - t0) * 1000)),
    )
    return {"matches_created": created}


def _generate_questions_for_match(found_item: dict[str, Any], lost_item: dict[str, Any]) -> list[str]:
    clues = json.loads(found_item.get("secret_clues_json") or "{}")
    expected = clues.get("expected_answers") or []
    if expected:
        return [str(entry["q"]) for entry in expected[:3]]

    # Dynamic non-leading detective questions derived from item attributes
    questions = [
        f"Describe any hidden mark, sticker, scratch, or inside compartment detail on the {found_item['category']}.",
        f"Approximately what time and exact spot near {lost_item['location_name']} did you last have it?",
    ]
    if found_item.get("brand") or found_item.get("color"):
        questions.append("What accessory, contents, or custom tag was with the item?")
    return questions


def node_verification_interrogator(state: DetectiveState) -> DetectiveState:
    t0 = time.perf_counter()
    created = state.get("matches_created") or []
    q_count = 0

    for entry in created:
        mid = entry["match_id"]
        found_item = entry["found_item"]
        lost_item = entry["lost_item"]
        questions = _generate_questions_for_match(found_item, lost_item)
        q_count += len(questions)

        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO verification_sessions (match_id, questions_json, verdict)
                VALUES (?, ?, 'pending')
                """,
                (mid, json.dumps(questions)),
            )

        _notify(
            lost_item["reporter_email"],
            "match_detected",
            "high",
            f"Potential Match {entry['match_code']} ({entry['scores']['overall_score']}%)",
            f"TraceBack AI matched your lost '{lost_item['title']}' with a found item at {found_item['location_name']}. Answer {len(questions)} verification questions to claim.",
            mid,
        )

    _log_agent(
        run_id=state["workflow_run_id"],
        item_id=state["item_id"],
        match_id=created[0]["match_id"] if created else None,
        agent_name="Verification Interrogator",
        agent_role="Ownership Challenge Generator",
        status="waiting_user" if created else "completed",
        summary=(
            f"Generated {q_count} non-leading ownership verification question(s) and notified owner(s)."
            if created
            else "No high-confidence match yet; item indexed for incoming reports."
        ),
        details={"questions_generated": q_count},
        duration_ms=max(8, int((time.perf_counter() - t0) * 1000)),
    )
    return {"questions_generated": q_count}


def _build_detective_graph():
    g = StateGraph(DetectiveState)
    g.add_node("intake_vision", node_intake_vision)
    g.add_node("cross_modal_matchmaker", node_cross_modal_matchmaker)
    g.add_node("verification_interrogator", node_verification_interrogator)

    g.add_edge(START, "intake_vision")
    g.add_edge("intake_vision", "cross_modal_matchmaker")
    g.add_edge("cross_modal_matchmaker", "verification_interrogator")
    g.add_edge("verification_interrogator", END)
    return g.compile()


DETECTIVE_GRAPH = _build_detective_graph()


def run_detective_intake_workflow(item_id: int) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise ValueError(f"Item #{item_id} not found.")
        item = dict(row)
        item["image_signature"] = json.loads(item.get("image_signature_json") or "{}")

    run_id = f"RUN-{uuid.uuid4().hex[:6].upper()}"
    final_state = DETECTIVE_GRAPH.invoke({
        "workflow_run_id": run_id,
        "item_id": item_id,
        "item": item,
    })
    return {
        "workflow_run_id": run_id,
        "matches_created": [
            {
                "match_id": m["match_id"],
                "match_code": m["match_code"],
                "overall_score": m["scores"]["overall_score"],
                "explanation": m["scores"]["explanation"],
            }
            for m in (final_state.get("matches_created") or [])
        ],
    }


def _evaluate_answers_against_clues(
    questions: list[str],
    user_answers: list[str],
    found_item: dict[str, Any],
    lost_item: dict[str, Any],
) -> tuple[float, str, str]:
    clues = json.loads(found_item.get("secret_clues_json") or "{}")
    expected_list = clues.get("expected_answers") or []
    lost_clues = json.loads(lost_item.get("secret_clues_json") or "{}")

    # Optional Gemini LLM verification if configured
    if settings.GEMINI_API_KEY and expected_list:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            prompt = json.dumps({
                "expected_clues": expected_list,
                "claimant_answers": list(zip(questions, user_answers)),
            })
            resp = httpx.post(
                url,
                json={
                    "systemInstruction": {"parts": [{"text": "Evaluate if the claimant's answers match the finder's hidden clues. Return JSON: {\"score_pct\": number 0-100, \"verdict\": \"verified\"|\"rejected\", \"reasoning\": string}."}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                },
                timeout=12.0,
            )
            resp.raise_for_status()
            parsed = json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
            return float(parsed["score_pct"]), str(parsed["verdict"]), str(parsed["reasoning"])
        except Exception:
            pass

    # Deterministic token-overlap + substring verification against finder's hidden clues
    if expected_list:
        per_q_scores: list[float] = []
        matched_details: list[str] = []
        for idx, exp in enumerate(expected_list):
            ans = (user_answers[idx] if idx < len(user_answers) else "").lower().strip()
            exp_text = str(exp["a"]).lower().strip()
            exp_tokens = {w for w in re.findall(r"[a-z0-9]+", exp_text) if len(w) > 2}
            ans_tokens = {w for w in re.findall(r"[a-z0-9]+", ans) if len(w) > 2}
            if not exp_tokens:
                per_q_scores.append(1.0)
                continue
            exact_hits = len(exp_tokens & ans_tokens)
            # Partial stem/prefix match for natural human phrasing (e.g. "photo" vs "photos", "metro" vs "metrocard")
            fuzzy_hits = 0.0
            for et in exp_tokens:
                if et in ans_tokens:
                    fuzzy_hits += 1.0
                elif any((et[:4] == at[:4] and len(et) >= 4 and len(at) >= 4) or et in at or at in et for at in ans_tokens):
                    fuzzy_hits += 0.75
            overlap = max(exact_hits, fuzzy_hits) / len(exp_tokens)
            q_score = min(1.0, overlap * 1.35)
            per_q_scores.append(q_score)
            matched_details.append(f"Q{idx+1}: {round(q_score * 100)}% clue match")
        score_pct = round((sum(per_q_scores) / len(per_q_scores)) * 100.0, 1)
        verdict = "verified" if score_pct >= 55.0 else "rejected"
        reasoning = (
            f"Evaluated {len(expected_list)} hidden ownership clues ({'; '.join(matched_details)}). "
            + ("Claimant demonstrated authentic knowledge of private item details."
               if verdict == "verified"
               else "Insufficient match with finder's hidden verification clues.")
        )
        return score_pct, verdict, reasoning

    # Fallback when finder left no hidden clues: check consistency with owner's private clues & exact item details
    private_ref = " ".join(str(v) for v in lost_clues.values())
    context_ref = f"{private_ref} {found_item.get('brand','')} {found_item.get('color','')} {lost_item['location_name']}"
    ref_tokens = {w for w in re.findall(r"[a-z0-9]+", context_ref.lower()) if len(w) > 2}
    ans_tokens = {w for w in re.findall(r"[a-z0-9]+", " ".join(user_answers).lower()) if len(w) > 2}
    overlap = len(ref_tokens & ans_tokens)
    if private_ref.strip():
        priv_tokens = {w for w in re.findall(r"[a-z0-9]+", private_ref.lower()) if len(w) > 2}
        priv_hit = len(priv_tokens & ans_tokens)
        score_pct = round(min(95.0, max(15.0, (priv_hit / max(len(priv_tokens), 1)) * 95.0)), 1)
    else:
        score_pct = round(min(88.0, max(20.0, overlap * 16.0)), 1)
    verdict = "verified" if score_pct >= 55.0 else "rejected"
    reasoning = f"Matched {overlap} verified item/context attribute(s) across lost and found records."
    return score_pct, verdict, reasoning


def verify_match_ownership(match_id: int, answers: list[str]) -> dict[str, Any]:
    t0 = time.perf_counter()
    run_id = f"VER-{uuid.uuid4().hex[:6].upper()}"

    with db_session() as conn:
        match = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        if not match:
            raise ValueError("Match not found.")
        lost_item = dict(conn.execute("SELECT * FROM items WHERE id = ?", (match["lost_item_id"],)).fetchone())
        found_item = dict(conn.execute("SELECT * FROM items WHERE id = ?", (match["found_item_id"],)).fetchone())
        session = conn.execute(
            "SELECT * FROM verification_sessions WHERE match_id = ? ORDER BY id DESC LIMIT 1",
            (match_id,),
        ).fetchone()
        questions = json.loads(session["questions_json"]) if session else _generate_questions_for_match(found_item, lost_item)

    score_pct, verdict, reasoning = _evaluate_answers_against_clues(questions, answers, found_item, lost_item)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    handoff_data = None

    with db_session() as conn:
        if session:
            conn.execute(
                """
                UPDATE verification_sessions
                SET answers_json = ?, verification_score = ?, verdict = ?, ai_reasoning = ?, decided_at = ?
                WHERE id = ?
                """,
                (json.dumps(answers), score_pct, verdict, reasoning, now_iso, session["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO verification_sessions (
                    match_id, questions_json, answers_json, verification_score, verdict, ai_reasoning, decided_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (match_id, json.dumps(questions), json.dumps(answers), score_pct, verdict, reasoning, now_iso),
            )

        conn.execute(
            "UPDATE matches SET status = ? WHERE id = ?",
            ("verified" if verdict == "verified" else "rejected", match_id),
        )

        if verdict == "verified":
            conn.execute(
                "UPDATE items SET status = 'verified' WHERE id IN (?, ?)",
                (lost_item["id"], found_item["id"]),
            )
            existing_handoff = conn.execute(
                "SELECT * FROM recovery_handoffs WHERE match_id = ?", (match_id,)
            ).fetchone()
            if not existing_handoff:
                pickup_code = f"REC-{secrets.token_hex(2).upper()}-{match_id:02d}"
                handoff_loc = f"Campus Security Detective Desk (near {found_item['location_name']})"
                conn.execute(
                    """
                    INSERT INTO recovery_handoffs (match_id, pickup_code, handoff_location, scheduled_time, status, notes)
                    VALUES (?, ?, ?, ?, 'ready_for_pickup', ?)
                    """,
                    (
                        match_id,
                        pickup_code,
                        handoff_loc,
                        now_iso,
                        f"Verified for {lost_item['reporter_name']} to claim from {found_item['reporter_name']}.",
                    ),
                )
            handoff_data = dict(
                conn.execute("SELECT * FROM recovery_handoffs WHERE match_id = ?", (match_id,)).fetchone()
            )

    _log_agent(
        run_id=run_id,
        item_id=lost_item["id"],
        match_id=match_id,
        agent_name="Truth & Ownership Evaluator",
        agent_role="Claim Verification Judge",
        status="completed",
        summary=f"Verification verdict: {verdict.upper()} ({score_pct}% match confidence).",
        details={"score_pct": score_pct, "verdict": verdict, "reasoning": reasoning},
        duration_ms=max(10, int((time.perf_counter() - t0) * 1000)),
    )

    if verdict == "verified" and handoff_data:
        _log_agent(
            run_id=run_id,
            item_id=found_item["id"],
            match_id=match_id,
            agent_name="Recovery & Notification Coordinator",
            agent_role="Handoff & Pickup Pass Issuer",
            status="completed",
            summary=f"Issued Recovery Pass {handoff_data['pickup_code']} and notified Owner & Finder.",
            details=handoff_data,
            duration_ms=8,
        )
        _notify(
            lost_item["reporter_email"],
            "ownership_verified",
            "success",
            f"Ownership Verified! Pickup Pass {handoff_data['pickup_code']}",
            f"Your claim for '{lost_item['title']}' is verified ({score_pct}%). Collect at {handoff_data['handoff_location']}.",
            match_id,
        )
        _notify(
            found_item["reporter_email"],
            "recovery_ready",
            "info",
            f"Owner Verified for {found_item['item_code']}",
            f"Verified owner {lost_item['reporter_name']} issued pass {handoff_data['pickup_code']} for handoff.",
            match_id,
        )
    else:
        _notify(
            lost_item["reporter_email"],
            "verification_failed",
            "warning",
            f"Verification Rejected for {match['match_code']}",
            f"Answers did not match private item details ({score_pct}%). Finder's hidden clues remain protected.",
            match_id,
        )

    return {
        "match_id": match_id,
        "verdict": verdict,
        "verification_score": score_pct,
        "ai_reasoning": reasoning,
        "recovery_handoff": handoff_data,
    }
