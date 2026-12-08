-- Lược đồ cơ sở dữ liệu SQLite cho Gia Đình Phật Tử Giác Viên
-- Chùa Viên Giác, số 417 Phạm Văn Thuận, KP3, phường Tam Hiệp, tỉnh Đồng Nai

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name TEXT NOT NULL,
  phap_danh TEXT NOT NULL DEFAULT '',
  age INTEGER NOT NULL CHECK (age >= 5 AND age <= 99),
  branch TEXT NOT NULL,
  phone TEXT NOT NULL UNIQUE,
  email TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL,
  password_salt TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'doan_sinh',
  created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
);

CREATE TABLE IF NOT EXISTS profile_photos (
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  jpeg BLOB NOT NULL,
  revision TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS registrations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  member_name TEXT NOT NULL,
  member_age INTEGER NOT NULL CHECK (member_age >= 5 AND member_age <= 99),
  member_branch TEXT NOT NULL,
  guardian_name TEXT NOT NULL DEFAULT '',
  contact_phone TEXT NOT NULL,
  member_note TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS branches (
  slug TEXT PRIMARY KEY,
  tab_age TEXT NOT NULL,
  tab_label TEXT NOT NULL,
  motto_badge TEXT NOT NULL,
  team_badge TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  track_title TEXT NOT NULL,
  steps_json TEXT NOT NULL,
  image_path TEXT NOT NULL,
  image_alt TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS calendar_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_date TEXT NOT NULL,
  lunar_label TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  time_range TEXT NOT NULL,
  location TEXT NOT NULL DEFAULT 'Chùa Viên Giác',
  summary TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_calendar_date ON calendar_events(event_date);

CREATE TABLE IF NOT EXISTS attendance (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_date TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('present', 'excused', 'absent')),
  reason TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (user_id, event_date)
);

CREATE TABLE IF NOT EXISTS notices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', '+7 hours'))
);

CREATE TABLE IF NOT EXISTS notice_reads (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  notice_id INTEGER NOT NULL REFERENCES notices(id) ON DELETE CASCADE,
  PRIMARY KEY (user_id, notice_id)
);

CREATE TABLE IF NOT EXISTS google_flows (
  token TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  subject TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '',
  expires_at INTEGER NOT NULL
);
