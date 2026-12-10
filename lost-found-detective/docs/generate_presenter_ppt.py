from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
SCREENSHOT = Path(
    "/Users/mayankkhubchandani/.gemini/antigravity/brain/309ca86e-b94d-4425-b85a-142ea8c71149/"
    "browser_evidence/0f9d516e-ce0a-44db-8336-bc160f1de44e/final_step_28.png"
)
OUT_PATH = ROOT / "docs" / "TraceBack_AI_Presenter_Deck.pptx"

BG = RGBColor(7, 9, 19)          # #070913
SURFACE = RGBColor(14, 20, 36)   # #0E1424
CARD = RGBColor(19, 27, 48)      # #131B30
BORDER = RGBColor(42, 55, 86)    # #2A3756
AMBER = RGBColor(245, 158, 11)   # #F59E0B
ROSE = RGBColor(225, 29, 72)     # #E11D48
CYAN = RGBColor(34, 211, 238)    # #22D3EE
EMERALD = RGBColor(16, 185, 129) # #10B981
BLUE = RGBColor(59, 130, 246)    # #3B82F6
WHITE = RGBColor(248, 250, 252)
SLATE = RGBColor(148, 163, 184)
SLATE_LT = RGBColor(214, 222, 234)


def set_bg(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG


def add_header(slide, tag: str, title: str, subtitle: str, page: int, total: int = 9):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = AMBER
    bar.line.fill.background()

    tb_tag = slide.shapes.add_textbox(Inches(0.7), Inches(0.28), Inches(9.5), Inches(0.28))
    p = tb_tag.text_frame.paragraphs[0]
    p.text = tag.upper()
    p.font.name = "Inter"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = AMBER

    tb_t = slide.shapes.add_textbox(Inches(0.7), Inches(0.55), Inches(11.9), Inches(0.52))
    p = tb_t.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Inter"
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb_s = slide.shapes.add_textbox(Inches(0.7), Inches(1.10), Inches(11.9), Inches(0.36))
    p = tb_s.text_frame.paragraphs[0]
    p.text = subtitle
    p.font.name = "Inter"
    p.font.size = Pt(13)
    p.font.color.rgb = SLATE

    tb_f = slide.shapes.add_textbox(Inches(0.7), Inches(7.10), Inches(10.0), Inches(0.25))
    pf = tb_f.text_frame.paragraphs[0]
    pf.text = "TraceBack AI  |  The Lost & Found Detective  |  PromptWars × NIAT_SVYASA"
    pf.font.name = "Inter"
    pf.font.size = Pt(10)
    pf.font.color.rgb = SLATE

    tb_p = slide.shapes.add_textbox(Inches(11.6), Inches(7.10), Inches(1.0), Inches(0.25))
    pp = tb_p.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{page} / {total}"
    pp.font.name = "JetBrains Mono"
    pp.font.size = Pt(10)
    pp.font.bold = True
    pp.font.color.rgb = AMBER


def add_card(slide, x, y, w, h, title: str, bullets: list[str], accent=AMBER, bg=CARD, title_size=15, body_size=12.5):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = BORDER
    box.line.width = Pt(1.25)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.18), Inches(y + 0.16), Inches(0.5), Inches(0.055))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.28), Inches(w - 0.36), Inches(h - 0.40))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Inter"
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = WHITE
    p0.space_after = Pt(8)

    for idx, line in enumerate(bullets):
        p = tf.add_paragraph()
        p.text = line
        p.font.name = "Inter"
        p.font.size = Pt(body_size)
        p.font.color.rgb = SLATE_LT
        p.space_after = Pt(6 if idx < len(bullets) - 1 else 0)
    return box


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------
    # SLIDE 1: Title & Opening Pitch
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = AMBER
    top_bar.line.fill.background()

    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.85), Inches(5.1), Inches(0.4))
    pill.adjustments[0] = 0.4
    pill.fill.solid()
    pill.fill.fore_color.rgb = SURFACE
    pill.line.color.rgb = AMBER
    p_pill = pill.text_frame.paragraphs[0]
    p_pill.alignment = PP_ALIGN.CENTER
    p_pill.text = "CHALLENGE: THE LOST & FOUND DETECTIVE  |  PROMPTWARS × NIAT_SVYASA"
    p_pill.font.name = "Inter"
    p_pill.font.size = Pt(10)
    p_pill.font.bold = True
    p_pill.font.color.rgb = AMBER

    tb = s1.shapes.add_textbox(Inches(0.75), Inches(1.48), Inches(11.8), Inches(1.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = "TraceBack AI"
    p1.font.name = "Inter"
    p1.font.size = Pt(54)
    p1.font.bold = True
    p1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = "AI-Powered Lost & Found Matching, Ownership Verification & Recovery Swarm"
    p2.font.name = "Inter"
    p2.font.size = Pt(22)
    p2.font.bold = True
    p2.font.color.rgb = AMBER
    p2.space_before = Pt(6)

    add_card(
        s1, 0.75, 3.45, 11.8, 1.45,
        "What This Prototype Does (20-Second Summary)",
        [
            "TraceBack AI replaces manual lost-and-found lists with an autonomous 5-agent LangGraph workflow. It matches lost and found items using images, descriptions, GPS location, and timestamps—verifies the real owner using private questions—notifies users—and issues a Recovery Pickup Pass."
        ],
        accent=CYAN, bg=SURFACE, title_size=14, body_size=13,
    )

    highlights = [
        ("4-Signal Match", "Image + Text + GPS + Time"),
        ("5 LangGraph Agents", "Intake to verified handover"),
        ("Anti-Fraud Quiz", "Private clues never exposed"),
        ("REC-XXXX Pass", "Safe desk pickup & closure"),
    ]
    for i, (h_t, h_d) in enumerate(highlights):
        add_card(s1, 0.75 + i * 3.0, 5.18, 2.8, 1.5, h_t, [h_d], accent=AMBER if i % 2 == 0 else EMERALD, bg=CARD, title_size=14, body_size=12)

    # -------------------------------------------------------------
    # SLIDE 2: Problem Statement
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 / Problem Statement", "Why Manual Lost & Found Systems Fail", "Key gaps in traditional campus and transit lost-and-found desks.", 2)

    probs = [
        ("1. Scattered Reports", ["• Lost & found posts sit across WhatsApp groups, emails, and manual registers with no central matching."], ROSE),
        ("2. Weak Keyword Search", ["• Different descriptions (e.g., 'Sony XM5' vs 'Black Headphones') never match with plain text search."], AMBER),
        ("3. False Ownership Claims", ["• Sharing item photos publicly lets anyone claim electronics or wallets without proving ownership."], ROSE),
        ("4. Broken Recovery Tracking", ["• Users aren't notified automatically, and desks lack a verified pass system for safe item handover."], CYAN),
    ]
    for i, (t, b, acc) in enumerate(probs):
        x = 0.7 if i % 2 == 0 else 6.75
        y = 1.78 if i < 2 else 4.35
        add_card(s2, x, y, 5.88, 2.32, t, b, accent=acc, title_size=16, body_size=13)

    # -------------------------------------------------------------
    # SLIDE 3: How the Prototype Works (5-Agent Overview)
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 / End-to-End Agentic Workflow", "How TraceBack AI Works: 5 Autonomous Steps", "Orchestrated on Python LangGraph StateGraph from intake to verified item recovery.", 3)

    flow = [
        ("Step 1\nIntake & Vision", "Uploads photo & extracts 8×8 perceptual hash + RGB color histogram.", CYAN),
        ("Step 2\nCross-Modal Match", "Scores opposite reports using Image, Text, GPS & Time.", AMBER),
        ("Step 3\nOwnership Quiz", "Asks non-leading questions from finder's hidden clues & alerts owner.", BLUE),
        ("Step 4\nTruth Evaluator", "Grades claimant answers; rejects <55%, verifies ≥55%.", ROSE),
        ("Step 5\nRecovery Pass", "Notifies both users, issues REC-XXXX pass & closes case.", EMERALD),
    ]
    for i, (t, d, acc) in enumerate(flow):
        x = 0.7 + i * 2.45
        add_card(s3, x, 1.85, 2.25, 2.75, t, [d], accent=acc, title_size=13.5, body_size=11.5)
        if i < 4:
            arr = s3.shapes.add_textbox(Inches(x + 2.24), Inches(3.0), Inches(0.22), Inches(0.4))
            pa = arr.text_frame.paragraphs[0]
            pa.text = "→"
            pa.font.size = Pt(18)
            pa.font.bold = True
            pa.font.color.rgb = AMBER

    add_card(
        s3, 0.7, 4.95, 11.93, 1.75,
        "Key Design Principle: Autonomous Where Helpful, Strict Where Safety Matters",
        [
            "• AI handles intake indexing, cross-modal candidate scoring, and quiz generation automatically.",
            "• Private finder clues stay hidden in the database—only genuine owners pass verification to unlock pickup.",
        ],
        accent=CYAN, bg=SURFACE, title_size=14, body_size=12.5,
    )

    # -------------------------------------------------------------
    # SLIDE 4: Step 1 & 2 (Image Analysis & 4-Signal Matching)
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 / Step 1 & Step 2 Deep-Dive", "Image Feature Extraction & 4-Signal Matching", "How Agent 1 (Vision Analyst) and Agent 2 (Matchmaker) compute transparent match scores.", 4)

    add_card(
        s4, 0.7, 1.78, 5.8, 2.4,
        "Agent 1: Intake & Vision Analyst",
        [
            "• Normalizes uploaded PNG/JPEG images (max 960×720) using Pillow.",
            "• Computes an 8×8 grayscale perceptual average hash (aHash) + 24-bin RGB color histogram.",
            "• Indexes brand, color, category, GPS coordinates, and timestamp.",
        ],
        accent=CYAN, title_size=15, body_size=12,
    )
    add_card(
        s4, 6.8, 1.78, 5.8, 2.4,
        "Agent 2: Cross-Modal Matchmaker Formula",
        [
            "• 34% Image Similarity — Hamming distance on aHash + RGB cosine similarity.",
            "• 34% Text & Attributes — Jaccard + overlap across title, brand, color & notes.",
            "• 18% Location Proximity — Haversine GPS distance decay.",
            "• 14% Timestamp Plausibility — Checks found_time logically follows lost_time.",
        ],
        accent=AMBER, title_size=15, body_size=12,
    )
    add_card(
        s4, 0.7, 4.45, 11.9, 2.25,
        "Example Real Match Output (MCH-004 — Academic Block C Wallet)",
        [
            "• Lost LF-L-004 (Brown Leather Wallet with Metro Card)  ↔  Found LF-F-DEMO (Found Brown Leather Wallet with Transit Card)",
            "• Breakdown: Image 100%  |  Text & Attrs 99.8%  |  Location 97.9% (47m apart)  |  Timestamp 96.0% (+0.8h)  →  Overall 99.0% Match",
        ],
        accent=EMERALD, bg=SURFACE, title_size=14.5, body_size=12,
    )

    # -------------------------------------------------------------
    # SLIDE 5: Step 3 & 4 (Private Quiz & Truth Evaluator)
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 / Step 3 & Step 4 Deep-Dive", "Ownership Verification & Anti-Fraud Protection", "How Agent 3 (Interrogator) and Agent 4 (Truth Evaluator) stop false claims.", 5)

    add_card(
        s5, 0.7, 1.78, 5.8, 2.55,
        "Agent 3: Verification Interrogator",
        [
            "• Finder stores secret details (e.g., sticker inside case, transit card color, scratch mark).",
            "• Public /api/dashboard redacts expected_answers completely.",
            "• Generates 2–3 non-leading challenge questions and alerts the owner via notifications.",
        ],
        accent=BLUE, title_size=15, body_size=12.5,
    )
    add_card(
        s5, 6.8, 1.78, 5.8, 2.55,
        "Agent 4: Truth & Ownership Evaluator",
        [
            "• Grades claimant answers against hidden clues (clue token overlap + optional Gemini API).",
            "• Score < 55%: Verdict REJECTED — hidden clues stay protected, fraud blocked.",
            "• Score ≥ 55%: Verdict VERIFIED — unlocks Recovery Pass generation.",
        ],
        accent=ROSE, title_size=15, body_size=12.5,
    )
    add_card(
        s5, 0.7, 4.6, 11.9, 2.1,
        "Tested Fraud vs Owner Behavior",
        [
            "• Wrong guess (e.g., 'blue plastic tag' for a wallet)  →  Verdict: REJECTED (0% clue match).",
            "• Authentic answers ('Namma Metro green card', 'passport photo inside sleeve')  →  Verdict: VERIFIED (100% clue match).",
        ],
        accent=AMBER, bg=SURFACE, title_size=14.5, body_size=12.5,
    )

    # -------------------------------------------------------------
    # SLIDE 6: Step 5 (Notifications, Recovery Pass & Handover)
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "05 / Step 5 Deep-Dive", "Notifications, Recovery Pickup Pass & Handover", "How Agent 5 (Recovery Coordinator) completes the loop safely.", 6)

    cards_s6 = [
        ("1. Instant Alerts", ["• Notifies Owner when a match is found, when verification succeeds/fails, and notifies Finder when pickup is ready."], CYAN),
        ("2. Recovery Pass (REC-XXXX)", ["• Generates a unique token (e.g., REC-9495-04) linked to Campus Security Detective Desk near the found spot."], AMBER),
        ("3. Confirmed Closure", ["• Desk/finder validates the REC-XXXX pass in the UI -> updates match & both items to RECOVERED and logs audit trace."], EMERALD),
    ]
    for i, (t, b, acc) in enumerate(cards_s6):
        add_card(s6, 0.7 + i * 4.05, 1.85, 3.85, 2.6, t, b, accent=acc, title_size=15, body_size=12.5)

    add_card(
        s6, 0.7, 4.75, 11.9, 1.95,
        "Campus Map & Agentic Audit Trail",
        [
            "• Campus Map (Leaflet + OpenStreetMap): Plots every Lost (L) and Found (F) pin with dashed AI Match Links.",
            "• Agentic Workflow Tab: Displays every LangGraph agent execution with run ID, status, summary, and millisecond timing.",
        ],
        accent=BLUE, bg=SURFACE, title_size=14.5, body_size=12.5,
    )

    # -------------------------------------------------------------
    # SLIDE 7: Live Prototype Output (Real Screenshot)
    # -------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 / Live Prototype Output", "Working End-to-End Flow Verified in Browser", "Real screenshot from http://127.0.0.1:8000 showing verified recovery completion.", 7)

    if SCREENSHOT.exists():
        frame = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(1.70), Inches(8.1), Inches(5.05))
        frame.adjustments[0] = 0.02
        frame.fill.solid()
        frame.fill.fore_color.rgb = SURFACE
        frame.line.color.rgb = EMERALD
        frame.line.width = Pt(1.5)
        s7.shapes.add_picture(str(SCREENSHOT), Inches(0.8), Inches(1.80), width=Inches(7.9))

    callouts = [
        ("Match Card (MCH-004)", "99% match with Image, Text, Location & Time bars + RECOVERED status.", EMERALD),
        ("Truth Evaluator Verdict", "AI Verdict: VERIFIED (100%) with transparent clue overlap reasoning.", CYAN),
        ("Recovery Pass Issued", "Pass REC-9495-04 generated & confirmed at Campus Security Desk.", AMBER),
        ("5 Working Views", "Detective Hub, Report Form, AI Matches, Campus Map & Agentic Workflow.", BLUE),
    ]
    for i, (ct, cd, acc) in enumerate(callouts):
        add_card(s7, 9.0, 1.70 + i * 1.28, 3.65, 1.16, ct, [cd], accent=acc, title_size=12.5, body_size=10.5)

    # -------------------------------------------------------------
    # SLIDE 8: Tech Stack & Quality Verification
    # -------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 / Architecture & Testing", "Clean Tech Stack & Verified Test Coverage", "Lightweight, modular stack built for reliability and speed.", 8)

    add_card(
        s8, 0.7, 1.78, 5.8, 2.45,
        "Frontend & Mapping",
        [
            "• React 18 + TypeScript + Vite + Tailwind CSS",
            "• Leaflet + OpenStreetMap cluster & match map",
            "• Real FileReader image upload preview + notifications bell",
        ],
        accent=CYAN, title_size=15, body_size=12.5,
    )
    add_card(
        s8, 6.8, 1.78, 5.8, 2.45,
        "Backend, AI & Database",
        [
            "• Python FastAPI + Pydantic v2 + LangGraph StateGraph",
            "• Pillow (PIL) perceptual aHash & RGB histogram matching",
            "• 7-table SQLite DB (users, items, matches, verification_sessions, recovery_handoffs, agent_logs, notifications)",
        ],
        accent=AMBER, title_size=15, body_size=12,
    )
    add_card(
        s8, 0.7, 4.5, 11.9, 2.2,
        "Automated Verification (3/3 Pytest Integration Tests Passing, 0 Warnings)",
        [
            "✓ test_dashboard_and_private_clue_redaction — Verifies seeded items, matches & redaction of expected_answers.",
            "✓ test_image_upload_matching_verification_and_recovery — Uploads PNG, matches >85%, rejects wrong guess, verifies owner, completes REC recovery.",
            "✓ test_demo_run_and_spa_serving — Verifies repeatable demo run, match dismissal, invalid-image 400 handling & React SPA serving.",
        ],
        accent=EMERALD, bg=SURFACE, title_size=14, body_size=11.5,
    )

    # -------------------------------------------------------------
    # SLIDE 9: Live Demo Checklist & Future Scope
    # -------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "08 / Live Demo & Future Scope", "5-Click Live Demo Guide for Judges", "How to demonstrate TraceBack AI smoothly in 60 seconds.", 9)

    add_card(
        s9, 0.7, 1.78, 7.2, 4.85,
        "Live Demo Order (http://127.0.0.1:8000)",
        [
            "1. Detective Hub: Show the preloaded items with photos and KPI counters.",
            "2. Click 'Run Detective Demo': Watch the 5-agent LangGraph workflow create MCH-004 (99% match).",
            "3. Click 'Verify Ownership →' → 'Fill Owner Demo Answers' → 'Submit to Truth Evaluator Agent'.",
            "4. Show AI Verdict VERIFIED (100%) + auto-filled Recovery Pass REC-XXXX → click 'Confirm Recovery'.",
            "5. Open 'Campus Map' and 'Agentic Workflow' tabs to show geo links and live agent logs.",
        ],
        accent=EMERALD, bg=SURFACE, title_size=15.5, body_size=13,
    )
    add_card(
        s9, 8.15, 1.78, 4.45, 2.3,
        "Bonus: Live Photo Test",
        [
            "• Open 'Report Lost / Found', upload any item photo, add a secret clue, and watch AI match it live!",
        ],
        accent=CYAN, title_size=14.5, body_size=12,
    )
    add_card(
        s9, 8.15, 4.33, 4.45, 2.3,
        "Future Production Scope",
        [
            "• CLIP / Gemini Vision vector embeddings",
            "• QR scanning at campus security desks",
            "• WhatsApp / SMS instant match alerts",
        ],
        accent=AMBER, title_size=14.5, body_size=12,
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    return OUT_PATH


if __name__ == "__main__":
    p = build_deck()
    chk = Presentation(str(p))
    print(f"Generated {p} ({len(chk.slides)} slides)")
