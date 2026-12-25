PRAGMA foreign_keys = ON;

-- ============================================================
-- USERS + SESSIONS (Auth + Demo account)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT,
    role          TEXT DEFAULT 'developer',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- CONVERSATIONS (expanded for Investigation panels)
-- ============================================================
CREATE TABLE IF NOT EXISTS conversations (
    id                    TEXT PRIMARY KEY,
    status                TEXT NOT NULL DEFAULT 'unknown'
                          CHECK (status IN ('resolved','escalated','failed','unknown')),
    outcome               TEXT NOT NULL DEFAULT 'inconclusive'
                          CHECK (outcome IN ('successful','failed','misleading_success','inconclusive')),
    customer_request      TEXT,
    agent_response        TEXT,
    failure_category      TEXT,
    intent                TEXT,
    channel               TEXT DEFAULT 'Web Chat',
    claim                 TEXT,
    actual_evidence       TEXT,
    expected_rule_id      INTEGER,
    failure_explanation   TEXT,
    recommended_correction TEXT,
    started_at            TEXT,
    ended_at              TEXT,
    updated_at            TEXT
);

CREATE INDEX IF NOT EXISTS idx_conversations_outcome ON conversations(outcome);
CREATE INDEX IF NOT EXISTS idx_conversations_intent ON conversations(intent);

-- ============================================================
-- MESSAGES (Panel 1: Conversation)
-- ============================================================
CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('customer','agent','system')),
    content         TEXT,
    timestamp       TEXT
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);

-- ============================================================
-- SPANS (Panel 2 & 3: Tool Execution Timeline + Evidence)
-- ============================================================
CREATE TABLE IF NOT EXISTS spans (
    id                TEXT PRIMARY KEY,
    conversation_id   TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    parent_span_id    TEXT,
    span_type         TEXT NOT NULL CHECK (span_type IN ('llm','tool','agent','retriever','custom')),
    name              TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'unknown' CHECK (status IN ('ok','error','timeout','unknown')),
    duration_ms       INTEGER,
    attributes        TEXT NOT NULL DEFAULT '{}',
    started_at        TEXT
);
CREATE INDEX IF NOT EXISTS idx_spans_conversation ON spans(conversation_id);
CREATE INDEX IF NOT EXISTS idx_spans_type_status ON spans(span_type, status);

-- ============================================================
-- FAILURES
-- ============================================================
CREATE TABLE IF NOT EXISTS failures (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    span_id          TEXT,
    failure_type     TEXT NOT NULL,
    severity         TEXT NOT NULL DEFAULT 'medium' CHECK (severity IN ('high','medium','low')),
    confidence       TEXT NOT NULL DEFAULT 'high' CHECK (confidence IN ('high','low','unknown')),
    diagnosis        TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_failures_conversation ON failures(conversation_id);
CREATE INDEX IF NOT EXISTS idx_failures_type ON failures(failure_type, severity);

-- ============================================================
-- EVALUATIONS (Judge scores + rationale)
-- ============================================================
CREATE TABLE IF NOT EXISTS evaluations (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id    TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    metric_name        TEXT NOT NULL,
    score              REAL,
    rationale          TEXT,
    evidence_span_ids  TEXT NOT NULL DEFAULT '[]',
    confidence         TEXT NOT NULL DEFAULT 'high' CHECK (confidence IN ('high','low','unknown')),
    created_at         TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_evaluations_conversation ON evaluations(conversation_id);

-- ============================================================
-- BUSINESS RULES
-- ============================================================
CREATE TABLE IF NOT EXISTS business_rules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_code   TEXT,
    name        TEXT NOT NULL,
    category    TEXT,
    description TEXT,
    severity    TEXT DEFAULT 'High' CHECK (severity IN ('Critical','High','Medium','Low')),
    status      TEXT DEFAULT 'Active' CHECK (status IN ('Active','Inactive','Warning')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- IMPROVEMENTS & RETESTING
-- ============================================================
CREATE TABLE IF NOT EXISTS improvements (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    change_type      TEXT,
    related_failure  TEXT,
    change_summary   TEXT,
    status           TEXT DEFAULT 'Planned' CHECK (status IN ('Planned','In Progress','Deployed')),
    passed_count     INTEGER DEFAULT 0,
    total_count      INTEGER DEFAULT 0,
    retest_score     INTEGER DEFAULT 0,
    updated_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- REGRESSION TESTS
-- ============================================================
CREATE TABLE IF NOT EXISTS regression_tests (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    input_snapshot   TEXT NOT NULL DEFAULT '[]',
    criteria         TEXT NOT NULL DEFAULT '{}',
    before_result    TEXT,
    after_result     TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);


-- ============================================================
-- ALERTS (anomaly detection)
-- ============================================================
CREATE TABLE IF NOT EXISTS alerts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_type       TEXT NOT NULL,
    severity         TEXT NOT NULL DEFAULT 'warning'
                     CHECK (severity IN ('critical','warning','info')),
    message          TEXT NOT NULL,
    metric_value     REAL,
    threshold        REAL,
    status           TEXT NOT NULL DEFAULT 'open'
                     CHECK (status IN ('open','acknowledged','resolved')),
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);