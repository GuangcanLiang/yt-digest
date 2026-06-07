"""
SQLite database schema for video metadata storage.
"""

SCHEMA_SQL = """
-- Core video table: one row per discovered video
CREATE TABLE IF NOT EXISTS videos (
    video_id        TEXT PRIMARY KEY,            -- YouTube video ID
    title           TEXT NOT NULL,
    description     TEXT DEFAULT '',
    channel_id      TEXT DEFAULT '',
    channel_title   TEXT DEFAULT '',
    channel_url     TEXT DEFAULT '',
    duration        INTEGER DEFAULT 0,           -- seconds
    view_count      INTEGER DEFAULT 0,
    like_count      INTEGER DEFAULT 0,
    comment_count   INTEGER DEFAULT 0,
    upload_date     TEXT DEFAULT '',             -- YYYYMMDD
    category_id     INTEGER DEFAULT 0,
    tags            TEXT DEFAULT '',             -- comma-separated
    thumb_url       TEXT DEFAULT '',
    language        TEXT DEFAULT 'en',
    
    -- Computed fields
    topic           TEXT DEFAULT '',             -- cs / math / ml / documentary
    difficulty      TEXT DEFAULT '',             -- beginner / intermediate / advanced
    format          TEXT DEFAULT '',             -- lecture / explainer / documentary
    quality_score   REAL DEFAULT 0.0,           -- LLM-assessed quality (0-10)
    is_clickbait    INTEGER DEFAULT 0,
    llm_reason      TEXT DEFAULT '',             -- Why recommended

    -- Metadata
    first_seen_at   TEXT DEFAULT (datetime('now')),
    last_seen_at    TEXT DEFAULT (datetime('now')),
    source          TEXT DEFAULT '',             -- 'channel' / 'search' / 'playlist'
    source_channel  TEXT DEFAULT '',             -- channel name that led to this
    UNIQUE(video_id)
);

-- Scoring cache: to avoid recomputing every run
CREATE TABLE IF NOT EXISTS scores (
    video_id        TEXT PRIMARY KEY,
    run_date        TEXT DEFAULT (date('now')),
    channel_score   REAL DEFAULT 0.0,
    engagement_score REAL DEFAULT 0.0,
    freshness_score REAL DEFAULT 0.0,
    relevance_score REAL DEFAULT 0.0,
    diversity_score REAL DEFAULT 0.0,
    final_score     REAL DEFAULT 0.0,
    FOREIGN KEY (video_id) REFERENCES videos(video_id)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_videos_upload_date ON videos(upload_date);
CREATE INDEX IF NOT EXISTS idx_videos_channel ON videos(channel_title);
CREATE INDEX IF NOT EXISTS idx_videos_topic ON videos(topic);
CREATE INDEX IF NOT EXISTS idx_scores_final ON scores(final_score DESC);
CREATE INDEX IF NOT EXISTS idx_videos_last_seen ON videos(last_seen_at);
"""

if __name__ == "__main__":
    import sqlite3
    db_path = "data/videos.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    conn.close()
    print(f"Schema applied to {db_path}")
