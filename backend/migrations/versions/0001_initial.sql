CREATE TABLE departments (
  id            INTEGER PRIMARY KEY,
  code          TEXT NOT NULL COLLATE NOCASE UNIQUE,
  name          TEXT NOT NULL,
  hod_user_id   INTEGER REFERENCES users(id)
);

CREATE TABLE users (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
  department_id INTEGER NOT NULL REFERENCES departments(id),
  active        INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  ai_mode       TEXT NOT NULL DEFAULT 'groq' CHECK (ai_mode IN ('groq', 'ollama')),
  local_model   TEXT
);

CREATE TABLE sessions (
  token_hash    TEXT PRIMARY KEY,
  user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at    TEXT NOT NULL
);

CREATE TABLE clubs (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL COLLATE NOCASE UNIQUE
);

CREATE TABLE categories (
  id                    INTEGER PRIMARY KEY,
  name                  TEXT NOT NULL COLLATE NOCASE UNIQUE,
  needs_resource_person INTEGER NOT NULL DEFAULT 1 CHECK (needs_resource_person IN (0, 1))
);
CREATE TABLE events (
  id                 INTEGER PRIMARY KEY,
  title              TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 200),
  start_date         TEXT NOT NULL,          -- YYYY-MM-DD
  end_date           TEXT NOT NULL,
  host_department_id INTEGER NOT NULL REFERENCES departments(id),
  category_id        INTEGER REFERENCES categories(id),
  venue              TEXT,
  state              TEXT NOT NULL DEFAULT 'pending'
                     CHECK (state IN ('pending', 'returned', 'approved')),
  return_reason      TEXT,
  created_by         INTEGER NOT NULL REFERENCES users(id),
  version            INTEGER NOT NULL DEFAULT 1,
  created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  updated_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  deleted_at         TEXT,
  CHECK (end_date >= start_date),
  CHECK ((state = 'returned') = (return_reason IS NOT NULL))
);
CREATE INDEX ix_events_dates ON events (start_date, end_date) WHERE deleted_at IS NULL;
CREATE INDEX ix_events_host  ON events (host_department_id, state) WHERE deleted_at IS NULL;

CREATE TABLE event_departments (
  event_id      INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  department_id INTEGER NOT NULL REFERENCES departments(id),
  PRIMARY KEY (event_id, department_id)
) WITHOUT ROWID;

CREATE TABLE event_clubs (
  event_id      INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  club_id       INTEGER NOT NULL REFERENCES clubs(id),
  PRIMARY KEY (event_id, club_id)
) WITHOUT ROWID;

CREATE TABLE event_members (
  event_id      INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  user_id       INTEGER NOT NULL REFERENCES users(id),
  role          TEXT NOT NULL CHECK (role IN ('in_charge', 'member')),
  PRIMARY KEY (event_id, user_id)
) WITHOUT ROWID;
CREATE UNIQUE INDEX ux_one_in_charge ON event_members (event_id) WHERE role = 'in_charge';
CREATE INDEX ix_members_user ON event_members (user_id);

CREATE TABLE activity_log (
  id            INTEGER PRIMARY KEY,
  event_id      INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  user_id       INTEGER NOT NULL REFERENCES users(id),
  action        TEXT NOT NULL,
  before        TEXT CHECK (before IS NULL OR json_valid(before)),
  after         TEXT CHECK (after IS NULL OR json_valid(after)),
  via_assistant INTEGER NOT NULL DEFAULT 0 CHECK (via_assistant IN (0, 1)),
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX ix_activity_event ON activity_log (event_id, id);
CREATE TABLE documents (
  id                INTEGER PRIMARY KEY,
  event_id          INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  type              TEXT NOT NULL
                    CHECK (type IN ('circular', 'profile', 'attendance', 'report', 'other')),
  original_name     TEXT NOT NULL,
  stored_name       TEXT NOT NULL UNIQUE,
  mime_type         TEXT NOT NULL,
  size_bytes        INTEGER NOT NULL CHECK (size_bytes > 0),
  sha256            TEXT NOT NULL,
  participant_count INTEGER CHECK (participant_count >= 0),
  index_status      TEXT NOT NULL DEFAULT 'queued'
                    CHECK (index_status IN ('queued', 'reading', 'ready', 'check_text', 'failed')),
  index_error       TEXT,
  uploaded_by       INTEGER NOT NULL REFERENCES users(id),
  uploaded_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  CHECK (participant_count IS NULL OR type = 'attendance'),
  UNIQUE (event_id, sha256)
);
CREATE INDEX ix_documents_event ON documents (event_id, type);

CREATE TABLE document_pages (
  document_id    INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  page           INTEGER NOT NULL,
  text           TEXT NOT NULL,
  source         TEXT NOT NULL CHECK (source IN ('typed', 'ocr', 'corrected')),
  ocr_confidence REAL,
  PRIMARY KEY (document_id, page)
) WITHOUT ROWID;

CREATE TABLE document_chunks (
  id            INTEGER PRIMARY KEY,
  document_id   INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  page          INTEGER NOT NULL,
  position      INTEGER NOT NULL,
  text          TEXT NOT NULL,
  embedding     BLOB NOT NULL,              -- 384 float32 values
  UNIQUE (document_id, position)
);

CREATE VIRTUAL TABLE chunk_search USING fts5 (
  text, content = 'document_chunks', content_rowid = 'id', tokenize = 'porter unicode61'
);
CREATE TRIGGER chunks_added AFTER INSERT ON document_chunks BEGIN
  INSERT INTO chunk_search (rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER chunks_removed AFTER DELETE ON document_chunks BEGIN
  INSERT INTO chunk_search (chunk_search, rowid, text) VALUES ('delete', old.id, old.text);
END;

CREATE TABLE resource_persons (
  id            INTEGER PRIMARY KEY,
  event_id      INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name          TEXT NOT NULL,
  designation   TEXT,
  organisation  TEXT,
  type          TEXT NOT NULL CHECK (type IN ('industry', 'academic', 'government', 'other')),
  document_id   INTEGER REFERENCES documents(id) ON DELETE SET NULL,
  confirmed_by  INTEGER REFERENCES users(id)   -- empty while it is only a suggestion
);
CREATE INDEX ix_persons_event ON resource_persons (event_id, type);
CREATE TABLE chat_messages (
  id            INTEGER PRIMARY KEY,
  user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role          TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
  content       TEXT NOT NULL,
  citations     TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(citations)),
  model         TEXT,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX ix_chat_user ON chat_messages (user_id, id);

CREATE TABLE proposals (
  id            TEXT PRIMARY KEY,
  user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  message_id    INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL,
  tool          TEXT NOT NULL,
  arguments     TEXT NOT NULL CHECK (json_valid(arguments)),
  event_id      INTEGER REFERENCES events(id) ON DELETE SET NULL,
  event_version INTEGER,
  state         TEXT NOT NULL DEFAULT 'waiting'
                CHECK (state IN ('waiting', 'approved', 'rejected', 'expired')),
  expires_at    TEXT NOT NULL,
  decided_at    TEXT
);
CREATE INDEX ix_proposals_user ON proposals (user_id, state);

CREATE TABLE staged_files (
  id            TEXT PRIMARY KEY,           -- a file attached in chat, before approval
  user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  original_name TEXT NOT NULL,
  stored_name   TEXT NOT NULL UNIQUE,
  mime_type     TEXT NOT NULL,
  size_bytes    INTEGER NOT NULL,
  sha256        TEXT NOT NULL,
  expires_at    TEXT NOT NULL
);

CREATE TABLE reports (
  id            INTEGER PRIMARY KEY,
  user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  question      TEXT NOT NULL,
  conditions    TEXT NOT NULL CHECK (json_valid(conditions)),
  status        TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft', 'running', 'ready', 'failed')),
  result        TEXT CHECK (result IS NULL OR json_valid(result)),
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  finished_at   TEXT
);
CREATE VIEW missing_documents AS
SELECT e.id AS event_id, need.type
FROM events e
LEFT JOIN categories c ON c.id = e.category_id
JOIN (SELECT 'circular' AS type UNION ALL SELECT 'profile'
      UNION ALL SELECT 'attendance' UNION ALL SELECT 'report') need
WHERE e.state = 'approved' AND e.deleted_at IS NULL
  AND CASE need.type WHEN 'circular' THEN e.start_date <= date('now', 'localtime')
                     ELSE e.end_date < date('now', 'localtime') END
  AND (need.type <> 'profile' OR coalesce(c.needs_resource_person, 1) = 1)
  AND NOT EXISTS (SELECT 1 FROM documents d WHERE d.event_id = e.id AND d.type = need.type);