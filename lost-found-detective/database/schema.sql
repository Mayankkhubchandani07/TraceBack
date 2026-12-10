PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('owner', 'finder', 'coordinator')),
    phone TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_code TEXT NOT NULL UNIQUE,
    item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN (
        'electronics', 'accessories', 'documents', 'bags', 'keys', 'wearables', 'other'
    )),
    brand TEXT DEFAULT '',
    color TEXT DEFAULT '',
    description TEXT NOT NULL,
    location_name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    event_timestamp TEXT NOT NULL,
    image_url TEXT DEFAULT '',
    image_signature_json TEXT NOT NULL DEFAULT '{}',
    secret_clues_json TEXT NOT NULL DEFAULT '{}',
    reporter_name TEXT NOT NULL,
    reporter_email TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN (
        'open', 'match_found', 'verifying', 'verified', 'recovered', 'closed'
    )),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_code TEXT NOT NULL UNIQUE,
    lost_item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    found_item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    image_similarity REAL NOT NULL DEFAULT 0.0,
    text_similarity REAL NOT NULL DEFAULT 0.0,
    location_score REAL NOT NULL DEFAULT 0.0,
    timestamp_score REAL NOT NULL DEFAULT 0.0,
    overall_score REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'suggested' CHECK (status IN (
        'suggested', 'verifying', 'verified', 'rejected', 'recovered'
    )),
    explanation TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(lost_item_id, found_item_id)
);

CREATE TABLE IF NOT EXISTS verification_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    questions_json TEXT NOT NULL DEFAULT '[]',
    answers_json TEXT NOT NULL DEFAULT '[]',
    verification_score REAL DEFAULT 0.0,
    verdict TEXT NOT NULL DEFAULT 'pending' CHECK (verdict IN ('pending', 'verified', 'rejected')),
    ai_reasoning TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    decided_at TEXT
);

CREATE TABLE IF NOT EXISTS recovery_handoffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    pickup_code TEXT NOT NULL UNIQUE,
    handoff_location TEXT NOT NULL,
    scheduled_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ready_for_pickup' CHECK (status IN (
        'ready_for_pickup', 'handed_over', 'completed'
    )),
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS agent_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_run_id TEXT NOT NULL,
    item_id INTEGER REFERENCES items(id) ON DELETE CASCADE,
    match_id INTEGER REFERENCES matches(id) ON DELETE CASCADE,
    agent_name TEXT NOT NULL,
    agent_role TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('completed', 'waiting_user', 'failed')),
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    duration_ms INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_email TEXT NOT NULL DEFAULT 'all',
    category TEXT NOT NULL CHECK (category IN (
        'match_detected', 'verification_needed', 'ownership_verified',
        'verification_failed', 'recovery_ready', 'item_recovered'
    )),
    severity TEXT NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'high', 'success', 'warning')),
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    match_id INTEGER REFERENCES matches(id) ON DELETE CASCADE,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_items_type_status ON items(item_type, status);
CREATE INDEX IF NOT EXISTS idx_matches_score ON matches(overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_read ON notifications(is_read);
