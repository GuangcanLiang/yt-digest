"""Database store — SQLite data access layer."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from src.config_loader import DATA_DIR
from src.database.schema import SCHEMA_SQL

DB_PATH = DATA_DIR / "videos.db"


def get_conn() -> sqlite3.Connection:
    """Get a database connection (ensure schema exists)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def upsert_video(conn: sqlite3.Connection, data: Dict[str, Any]) -> bool:
    """Insert or update a video record. Returns True if new."""
    existing = conn.execute(
        "SELECT video_id FROM videos WHERE video_id = ?", (data["video_id"],)
    ).fetchone()

    is_new = existing is None
    now = datetime.now().isoformat()

    if is_new:
        conn.execute(
            """INSERT INTO videos (
                video_id, title, description, channel_id, channel_title,
                channel_url, duration, view_count, like_count, comment_count,
                upload_date, category_id, tags, thumb_url, language,
                first_seen_at, last_seen_at, source, source_channel
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                data["video_id"],
                data.get("title", ""),
                data.get("description", "")[:2000],
                data.get("channel_id", ""),
                data.get("channel_title", ""),
                data.get("channel_url", ""),
                data.get("duration", 0),
                data.get("view_count", 0),
                data.get("like_count", 0),
                data.get("comment_count", 0),
                data.get("upload_date", ""),
                data.get("category_id", 0),
                data.get("tags", ""),
                data.get("thumb_url", ""),
                data.get("language", "en"),
                now,
                now,
                data.get("source", "search"),
                data.get("source_channel", ""),
            ),
        )
    else:
        conn.execute(
            """UPDATE videos SET
                title=?, description=?, channel_id=?, channel_title=?,
                channel_url=?, duration=?, view_count=?, like_count=?,
                comment_count=?, upload_date=?, category_id=?, tags=?,
                thumb_url=?, language=?, last_seen_at=?, source=?, source_channel=?
            WHERE video_id=?""",
            (
                data.get("title", ""),
                data.get("description", "")[:2000],
                data.get("channel_id", ""),
                data.get("channel_title", ""),
                data.get("channel_url", ""),
                data.get("duration", 0),
                data.get("view_count", 0),
                data.get("like_count", 0),
                data.get("comment_count", 0),
                data.get("upload_date", ""),
                data.get("category_id", 0),
                data.get("tags", ""),
                data.get("thumb_url", ""),
                data.get("language", "en"),
                now,
                data.get("source", "search"),
                data.get("source_channel", ""),
                data["video_id"],
            ),
        )

    conn.commit()
    return is_new


def update_llm_eval(conn: sqlite3.Connection, video_id: str, eval_data: Dict[str, Any]):
    """Store LLM evaluation results."""
    conn.execute(
        """UPDATE videos SET
            topic=?, difficulty=?, format=?,
            quality_score=?, is_clickbait=?, llm_reason=?
        WHERE video_id=?""",
        (
            eval_data.get("topic", ""),
            eval_data.get("difficulty", ""),
            eval_data.get("format", ""),
            eval_data.get("quality_score", 0.0),
            1 if eval_data.get("is_clickbait", False) else 0,
            eval_data.get("reason", ""),
            video_id,
        ),
    )
    conn.commit()


def save_score(conn: sqlite3.Connection, video_id: str, scores: Dict[str, float]):
    """Save computed score components."""
    conn.execute(
        """INSERT OR REPLACE INTO scores
            (video_id, run_date, channel_score, engagement_score,
             freshness_score, relevance_score, diversity_score, final_score)
        VALUES (?, date('now'), ?, ?, ?, ?, ?, ?)""",
        (
            video_id,
            scores.get("channel", 0),
            scores.get("engagement", 0),
            scores.get("freshness", 0),
            scores.get("relevance", 0),
            scores.get("diversity", 0),
            scores.get("final", 0),
        ),
    )
    conn.commit()


def get_todays_candidates(conn: sqlite3.Connection, min_score: float = 0) -> List[Dict]:
    """Get all videos scored today above threshold, ordered by score."""
    rows = conn.execute(
        """SELECT v.*, s.final_score, s.channel_score, s.engagement_score,
                  s.freshness_score, s.relevance_score, s.diversity_score
        FROM videos v
        JOIN scores s ON v.video_id = s.video_id
        WHERE s.run_date = date('now') AND s.final_score >= ?
        ORDER BY s.final_score DESC""",
        (min_score,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_recent_videos(conn: sqlite3.Connection, limit: int = 20) -> List[Dict]:
    """Get recently discovered videos (not yet scored today)."""
    rows = conn.execute(
        """SELECT v.* FROM videos v
        LEFT JOIN scores s ON v.video_id = s.video_id AND s.run_date = date('now')
        WHERE s.video_id IS NULL
        ORDER BY v.last_seen_at DESC
        LIMIT ?""",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def video_exists(conn: sqlite3.Connection, video_id: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM videos WHERE video_id = ?", (video_id,)
    ).fetchone() is not None


def close(conn: sqlite3.Connection):
    conn.close()
