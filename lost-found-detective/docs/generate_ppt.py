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
    "browser_evidence/0f9d516e-ce0a-44db-8336-bc160f1de44e/final_step_10.png"
)
OUT_PATH = ROOT / "docs" / "TraceBack_AI_Lost_Found_Detective.pptx"

BG = RGBColor(7, 9, 19)          # #070913
SURFACE = RGBColor(14, 20, 36)   # #0E1424
CARD = RGBColor(18, 25, 45)      # #12192D
BORDER = RGBColor(38, 49, 77)    # #26314D
AMBER = RGBColor(245, 158, 11)   # #F59E0B
ROSE = RGBColor(225, 29, 72)     # #E11D48
CYAN = RGBColor(34, 211, 238)    # #22D3EE
EMERALD = RGBColor(16, 185, 129) # #10B981
BLUE = RGBColor(59, 130, 246)    # #3B82F6
WHITE = RGBColor(248, 250, 252)
SLATE = RGBColor(148, 163, 184)
SLATE_LT = RGBColor(203, 213, 225)


def set_bg(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG


def add_header(slide, section: str, title: str, subtitle: str, page_num: int):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = AMBER
    bar.line.fill.background()

    tb_sec = slide.shapes.add_textbox(Inches(0.65), Inches(0.26), Inches(9.0), Inches(0.28))
    p = tb_sec.text_frame.paragraphs[0]
    p.text = section.upper()
    p.font.name = "Inter"
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = AMBER

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.5), Inches(11.8), Inches(0.55))
    p = tb.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Inter"
    p.font.size = Pt(25)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb_sub = slide.shapes.add_textbox(Inches(0.65), Inches(1.05), Inches(11.8), Inches(0.35))
    p = tb_sub.text_frame.paragraphs[0]
    p.text = subtitle
    p.font.name = "Inter"
    p.font.size = Pt(12.5)
    p.font.color.rgb = SLATE

    tb_ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.12), Inches(10.0), Inches(0.25))
    p_ft = tb_ft.text_frame.paragraphs[0]
    p_ft.text = "TraceBack AI  |  The Lost & Found Detective  |  PromptWars × NIAT_SVYASA"
    p_ft.font.name = "Inter"
    p_ft.font.size = Pt(9.5)
    p_ft.font.color.rgb = SLATE

    tb_pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(0.9), Inches(0.25))
    p_pg = tb_pg.text_frame.paragraphs[0]
    p_pg.alignment = PP_ALIGN.RIGHT
    p_pg.text = f"{page_num} / 10"
    p_pg.font.name = "JetBrains Mono"
    p_pg.font.size = Pt(9.5)
    p_pg.font.color.rgb = AMBER


def add_card(slide, x, y, w, h, title: str, lines: list[str], accent=AMBER, bg=CARD, title_size=13.5, body_size=11):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = BORDER
    box.line.width = Pt(1.2)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.14), Inches(y + 0.12), Inches(0.45), Inches(0.05))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.14), Inches(y + 0.22), Inches(w - 0.28), Inches(h - 0.32))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Inter"
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = WHITE
    p0.space_after = Pt(6)

    for idx, line in enumerate(lines):
        p = tf.add_paragraph()
        p.text = line
        p.font.name = "Inter"
        p.font.size = Pt(body_size)
        p.font.color.rgb = SLATE_LT
        p.space_after = Pt(4 if idx < len(lines) - 1 else 0)
    return box


def build_ppt() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: Title
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = AMBER
    top_bar.line.fill.background()

    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.95), Inches(4.8), Inches(0.38))
    pill.adjustments[0] = 0.4
    pill.fill.solid()
    pill.fill.fore_color.rgb = SURFACE
    pill.line.color.rgb = AMBER
    p_pill = pill.text_frame.paragraphs[0]
    p_pill.alignment = PP_ALIGN.CENTER
    p_pill.text = "CHALLENGE: THE LOST & FOUND DETECTIVE  |  PROMPTWARS × NIAT_SVYASA"
    p_pill.font.name = "Inter"
    p_pill.font.size = Pt(9.5)
    p_pill.font.bold = True
    p_pill.font.color.rgb = AMBER

    tb = s1.shapes.add_textbox(Inches(0.75), Inches(1.55), Inches(11.6), Inches(1.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = "TraceBack AI"
    p1.font.name = "Inter"
    p1.font.size = Pt(54)
    p1.font.bold = True
    p1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = "Autonomous Multi-Modal Matching, Ownership Verification & Recovery Swarm"
    p2.font.name = "Inter"
    p2.font.size = Pt(23)
    p2.font.bold = True
    p2.font.color.rgb = AMBER
    p2.space_before = Pt(8)

    tb_sub = s1.shapes.add_textbox(Inches(0.75), Inches(3.6), Inches(10.8), Inches(0.95))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    ps = tf_sub.paragraphs[0]
    ps.text = (
        "An AI-powered Lost & Found platform that matches lost and found items using images, "
        "descriptions, timestamps, and locations—autonomously verifies ownership through private "
        "questions, notifies users, and coordinates safe recovery."
    )
    ps.font.name = "Inter"
    ps.font.size = Pt(14.5)
    ps.font.color.rgb = SLATE_LT

    tiles = [
        ("4 Signals", "Cross-Modal Matching", "Image + Text + GPS + Timestamp"),
        ("5 Agents", "LangGraph Swarm", "Autonomous intake to recovery"),
        ("Zero Leaks", "Private Clue Guard", "Hidden finder answers never exposed"),
        ("REC-XXXX", "Verified Recovery Pass", "Digital pass for safe desk handoff"),
    ]
    for i, (num, head, desc) in enumerate(tiles):
        add_card(s1, 0.75 + i * 3.0, 4.95, 2.8, 1.65, f"{num} — {head}", [desc], accent=AMBER if i % 2 == 0 else CYAN, bg=SURFACE, title_size=13, body_size=11)

    # SLIDE 2: Problem Statement
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 / Problem Statement", "Why Current Lost & Found Systems Fail", "Manual noticeboards and chat groups cannot match items reliably or prevent false claims.", 2)

    problems = [
        ("Scattered & Unstructured Reports", ["• Lost items are posted across WhatsApp groups, emails, and physical security desks with no unified search."], ROSE),
        ("No Multi-Modal Correlation", ["• Text-only search misses matches when two users describe the same item differently (e.g., 'Sony XM5' vs 'Black Headphones')."], AMBER),
        ("Fraudulent / False Claims", ["• Publicly posting full photos and details lets anyone claim valuable electronics or wallets without proving ownership."], ROSE),
        ("Broken Recovery Loop", ["• Even when an item is found, finders and owners lack automated notifications, verification workflows, and pickup tracking."], CYAN),
    ]
    coords = [(0.65, 1.75), (6.75, 1.75), (0.65, 4.35), (6.75, 4.35)]
    for (t, l, acc), (x, y) in zip(problems, coords):
        add_card(s2, x, y, 5.9, 2.35, t, l, accent=acc, title_size=15, body_size=12)

    # SLIDE 3: Solution Overview
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 / Solution Overview", "TraceBack AI: Intelligent Lost & Found Detective", "From image upload and cross-modal matching to private verification and verified handover.", 3)

    steps = [
        ("1. Report & Hash", "Owner or finder uploads photo, description, GPS location, timestamp, and optional private clue.", CYAN),
        ("2. Cross-Modal Match", "AI Detective compares open opposite reports across 4 weighted signals and ranks top candidates.", AMBER),
        ("3. Ownership Quiz", "Verification Interrogator generates non-leading questions from the finder's hidden clues.", BLUE),
        ("4. Pass & Recovery", "Truth Evaluator verifies answers, notifies both users, and issues Pickup Pass REC-XXXX.", EMERALD),
    ]
    for i, (t, d, c) in enumerate(steps):
        add_card(s3, 0.65 + i * 3.05, 1.75, 2.88, 2.55, t, [d], accent=c, title_size=14, body_size=11.5)

    add_card(
        s3, 0.65, 4.6, 12.0, 2.15,
        "Built for Accuracy, Privacy & Real-World Usability",
        [
            "• Real pixel-level image analysis using Pillow (8×8 perceptual average hash + 24-bin RGB color histogram) stored per report.",
            "• Private clues (`expected_answers`) are strictly redacted from public gallery APIs so claimants must prove genuine ownership.",
            "• Interactive Leaflet + OpenStreetMap view links lost & found coordinates visually with match confidence lines.",
        ],
        accent=AMBER, bg=SURFACE, title_size=14, body_size=11.5,
    )

    # SLIDE 4: Cross-Modal Matching Engine
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 / Multi-Modal Intelligence", "4-Signal Cross-Modal Similarity Scoring Engine", "Every candidate match displays an inspectable breakdown across Image, Text, Geo, and Time.", 4)

    signals = [
        ("34% — Image Similarity", [
            "• Computes 8×8 grayscale perceptual aHash (Hamming distance) + normalized RGB histogram cosine similarity.",
            "• Graceful fallback to category & color matching if no photo is uploaded.",
        ], CYAN),
        ("34% — Text & Attributes", [
            "• Stopword-filtered tokenization combining Jaccard + overlap coefficient across title, brand, color, and description.",
            "• Rewards matching brand/category pairs.",
        ], BLUE),
        ("18% — Geospatial Proximity", [
            "• Computes Haversine distance (km) between lost and found GPS coordinates.",
            "• Exponential decay tailored for campus & transit hubs (0.05 km → ~98%).",
        ], EMERALD),
        ("14% — Timestamp Plausibility", [
            "• Evaluates Δt = found_time − lost_time.",
            "• High score when found shortly after lost; penalizes impossible negative time gaps.",
        ], AMBER),
    ]
    for i, (t, l, acc) in enumerate(signals):
        x = 0.65 if i % 2 == 0 else 6.75
        y = 1.75 if i < 2 else 4.35
        add_card(s4, x, y, 5.9, 2.35, t, l, accent=acc, title_size=14.5, body_size=11.5)

    # SLIDE 5: 5-Agent LangGraph Swarm
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 / Agentic Workflow", "5-Agent LangGraph Detective Swarm Architecture", "Orchestrated with Python LangGraph StateGraph and logged transparently in agent_logs.", 5)

    agents = [
        ("1. Intake &\nVision Analyst", "Extracts 8×8 image aHash, RGB histogram, and visual metadata.", CYAN),
        ("2. Cross-Modal\nMatchmaker", "Scans opposite-type reports and scores candidate matches.", AMBER),
        ("3. Verification\nInterrogator", "Generates private non-leading quiz questions and alerts owner.", BLUE),
        ("4. Truth\nEvaluator", "Grades claimant answers against finder's hidden clues.", ROSE),
        ("5. Recovery\nCoordinator", "Issues REC-XXXX pass, notifies both parties, closes case.", EMERALD),
    ]
    for i, (name, desc, col) in enumerate(agents):
        x = 0.65 + i * 2.45
        add_card(s5, x, 1.85, 2.28, 2.65, name, [desc], accent=col, title_size=13, body_size=11)
        if i < 4:
            arr = s5.shapes.add_textbox(Inches(x + 2.27), Inches(2.95), Inches(0.2), Inches(0.35))
            pa = arr.text_frame.paragraphs[0]
            pa.text = "→"
            pa.font.size = Pt(16)
            pa.font.bold = True
            pa.font.color.rgb = AMBER

    add_card(
        s5, 0.65, 4.85, 12.0, 1.85,
        "Full Auditability & Optional LLM Enhancement",
        [
            "• Every agent execution records workflow_run_id, duration_ms, status, and structured summary in SQLite.",
            "• Truth Evaluator runs deterministic semantic clue-overlap out of the box and upgrades seamlessly to Gemini API when GEMINI_API_KEY is set.",
        ],
        accent=CYAN, bg=SURFACE, title_size=13.5, body_size=11.5,
    )

    # SLIDE 6: Ownership Verification & Privacy
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "05 / Ownership Verification & Safety", "Protecting Items From False Claims With Private Clue Challenges", "Only the true owner knows hidden scratches, stickers, or pouch contents.", 6)

    add_card(
        s6, 0.65, 1.75, 5.8, 2.45,
        "How Private Clues Stay Protected",
        [
            "• Finders record private details (e.g., 'cyan wave sticker on right earcup', 'Namma Metro green card').",
            "• Public /api/dashboard responses strip expected_answers and expose only question_count.",
            "• Verification Interrogator asks questions without hinting the answer.",
        ],
        accent=ROSE, title_size=14, body_size=11.5,
    )
    add_card(
        s6, 6.85, 1.75, 5.8, 2.45,
        "Verification Verdict & Pickup Pass",
        [
            "• Answers scoring < 55% are REJECTED and logged with AI reasoning; clues stay secret.",
            "• Answers scoring ≥ 55% are VERIFIED; Recovery Coordinator generates a unique Pickup Pass (REC-XXXX).",
            "• Both Owner and Finder receive instant notifications with desk pickup details.",
        ],
        accent=EMERALD, title_size=14, body_size=11.5,
    )
    add_card(
        s6, 0.65, 4.5, 12.0, 2.2,
        "Example Verified Case (MCH-004 — Academic Block C Wallet)",
        [
            "• Q1: 'Which metro/transit card color is inside the front slot?'  →  Claimant: 'Namma Metro green card' (100% overlap)",
            "• Q2: 'What personal item is kept inside the inner transparent sleeve?'  →  Claimant: 'passport photo inside sleeve' (100% overlap)",
            "• Verdict: VERIFIED (100%)  →  Issued Recovery Pass REC-7382-04 for Campus Security Detective Desk.",
        ],
        accent=AMBER, bg=SURFACE, title_size=14, body_size=11.5,
    )

    # SLIDE 7: Live Platform Showcase
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 / Live Prototype Showcase", "Working Application Verified End-to-End in Live Browser", "Real screenshot captured from http://127.0.0.1:8000 during live demo execution.", 7)

    if SCREENSHOT.exists():
        frame = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.68), Inches(8.1), Inches(5.1))
        frame.adjustments[0] = 0.02
        frame.fill.solid()
        frame.fill.fore_color.rgb = SURFACE
        frame.line.color.rgb = AMBER
        frame.line.width = Pt(1.5)
        s7.shapes.add_picture(str(SCREENSHOT), Inches(0.75), Inches(1.78), width=Inches(7.9))

    highlights = [
        ("Detective Hub", "KPI strip, search/category filters, and visual Lost & Found gallery."),
        ("Report Lost / Found", "Real image upload with FileReader preview & hidden clue capture."),
        ("AI Matches & Quiz", "Side-by-side photos, 4-signal bars, verification quiz & REC pass."),
        ("Campus Map", "Leaflet + OSM markers linking lost & found pairs geographically."),
        ("Agentic Workflow", "Live LangGraph execution logs and agent pipeline view."),
    ]
    for i, (ht, hd) in enumerate(highlights):
        add_card(s7, 8.95, 1.68 + i * 1.03, 3.72, 0.94, ht, [hd], accent=AMBER if i % 2 == 0 else CYAN, title_size=11.5, body_size=9.5)

    # SLIDE 8: Tech Stack & DB Schema
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 / Technical Architecture", "Full-Stack Implementation & 7-Table Relational Database", "Fast, self-contained architecture ready for instant hackathon deployment.", 8)

    add_card(
        s8, 0.65, 1.75, 5.8, 2.45,
        "Frontend (React + TypeScript)",
        [
            "• React 18 + TypeScript + Vite 6 + Tailwind CSS",
            "• Leaflet + OpenStreetMap interactive cluster map",
            "• Lucide icons & real-time notification bell",
            "• Client-side FileReader image upload preview",
        ],
        accent=CYAN, title_size=14, body_size=11.5,
    )
    add_card(
        s8, 6.85, 1.75, 5.8, 2.45,
        "Backend & AI (Python)",
        [
            "• FastAPI + Pydantic v2 + Uvicorn ASGI",
            "• LangGraph StateGraph 5-agent pipeline",
            "• Pillow (PIL) perceptual aHash & RGB histogram engine",
            "• Optional Gemini LLM integration for verification grading",
        ],
        accent=AMBER, title_size=14, body_size=11.5,
    )
    add_card(
        s8, 0.65, 4.45, 12.0, 2.3,
        "Relational SQLite Database (7 Tables with Foreign Keys & Indexes)",
        [
            "• Core Entities: users, items (with image_signature_json & secret_clues_json)",
            "• AI Matching & Governance: matches, verification_sessions, recovery_handoffs",
            "• Observability & Alerts: agent_logs, notifications",
        ],
        accent=EMERALD, bg=SURFACE, title_size=14, body_size=11.5,
    )

    # SLIDE 9: Automated Testing & Verification
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "08 / Verification & Quality", "Automated End-to-End Tests & Live Browser Validation", "Every core claim—image matching, clue redaction, rejection, verification, and recovery—is tested.", 9)

    add_card(
        s9, 0.65, 1.75, 12.0, 2.85,
        "Automated Pytest Suite (3/3 Integration Tests Passing in 0.33s)",
        [
            "✓ test_dashboard_and_private_clue_redaction — Confirms 8 seeded items, initial matches, and zero exposure of expected_answers in public APIs.",
            "✓ test_image_upload_matching_verification_and_recovery — Uploads real PNG images, runs LangGraph matching (>85%), rejects wrong answer, verifies authentic answer, issues REC pass, and completes recovery.",
            "✓ test_demo_run_and_spa_serving — Verifies one-click Detective Demo and React SPA serving on FastAPI.",
        ],
        accent=EMERALD, title_size=14, body_size=11.5,
    )

    add_card(
        s9, 0.65, 4.85, 12.0, 1.9,
        "Live Browser Verification Highlights (http://127.0.0.1:8000)",
        [
            "• Zero console errors and zero failed network requests across Detective Hub, AI Matches, and Verification flows.",
            "• Confirmed real PNG previews, dynamic KPI updates, AI Verdict: VERIFIED (100%), and Recovery Pass issuance.",
        ],
        accent=CYAN, bg=SURFACE, title_size=13.5, body_size=11.5,
    )

    # SLIDE 10: Future Scope & Live Demo
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "09 / Roadmap & Live Demo", "Future Enhancements & 1-Minute Hackathon Demo Flow", "Scalable from campus lost & found to airports, metro networks, and city-wide events.", 10)

    add_card(
        s10, 0.65, 1.75, 5.8, 2.45,
        "Future Production Scope",
        [
            "• Multimodal CLIP / Gemini Vision vector embeddings via pgvector.",
            "• QR-code scanning at campus security & metro lost-property desks.",
            "• Instant WhatsApp / SMS / Push alerts via Twilio & Firebase.",
        ],
        accent=CYAN, title_size=14, body_size=11.5,
    )
    add_card(
        s10, 6.85, 1.75, 5.8, 2.45,
        "Target Deployment Domains",
        [
            "• University Campuses (NIAT / SVYASA & tech parks)",
            "• Metro Rail & Airport Terminals",
            "• Stadiums, Conferences & Music Festivals",
        ],
        accent=AMBER, title_size=14, body_size=11.5,
    )
    add_card(
        s10, 0.65, 4.45, 12.0, 2.3,
        "Live Judge Demo Walkthrough (http://127.0.0.1:8000)",
        [
            "1. Click 'Run Detective Demo' -> Watch LangGraph match Found Wallet to Lost Wallet MCH-004 (99% score).",
            "2. Click 'Verify Ownership ->' -> Fill owner demo answers -> Submit to Truth Evaluator -> Get Recovery Pass REC-XXXX.",
            "3. Click 'Confirm Recovery' -> Case transitions to RECOVERED; inspect Campus Map & Agentic Workflow logs.",
        ],
        accent=EMERALD, bg=SURFACE, title_size=14, body_size=11.5,
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    return OUT_PATH


if __name__ == "__main__":
    p = build_ppt()
    chk = Presentation(str(p))
    print(f"Saved {p} ({len(chk.slides)} slides)")
