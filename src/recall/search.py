"""Recall videos from keyword search queries."""

from src.config_loader import load_queries, load_exclude_keywords, load_duration_params
from src.database import store
from src.recall.base import search_yt


def _title_contains_excluded(title: str, exclude_keywords: list[str]) -> bool:
    """Check if a video title contains any excluded keyword (case-insensitive)."""
    lower = title.lower()
    for kw in exclude_keywords:
        if kw.lower() in lower:
            return True
    return False


def _duration_in_range(duration: int, params: dict) -> bool:
    """Check if video duration is within allowed range."""
    min_dur = params.get("min", 0)
    max_dur = params.get("max", 7200)
    return min_dur <= duration <= max_dur


def recall_from_search(db_conn) -> int:
    """Discover videos by executing configured search queries.

    For each query, fetches up to 5 results.  Results are deduplicated
    by video_id, filtered by exclude keywords and duration range, then
    upserted into the database with source='search'.

    Returns:
        Count of newly added videos.
    """
    queries = load_queries()
    exclude_keywords = load_exclude_keywords()
    duration_params = load_duration_params()

    seen_ids: set[str] = set()
    new_count = 0

    for query in queries:
        videos = search_yt(query, limit=5)

        for item in videos:
            video_id = item.get("id")
            if not video_id or video_id in seen_ids:
                continue
            seen_ids.add(video_id)

            title = item.get("title", "")

            # Filter by exclude keywords
            if _title_contains_excluded(title, exclude_keywords):
                continue

            # Filter by duration
            duration = item.get("duration", 0) or 0
            if not _duration_in_range(duration, duration_params):
                continue

            data = {
                "video_id": video_id,
                "title": title,
                "description": (item.get("description", "") or "")[:2000],
                "channel_id": item.get("channel_id", "") or item.get("uploader_id", ""),
                "channel_title": item.get("channel", "") or item.get("uploader", ""),
                "channel_url": item.get("channel_url", "") or "",
                "duration": duration,
                "view_count": item.get("view_count", 0) or 0,
                "upload_date": item.get("upload_date", "") or "",
                "thumb_url": item.get("thumbnail", "") or "",
                "source": "search",
                "source_channel": "",
            }
            is_new = store.upsert_video(db_conn, data)
            if is_new:
                new_count += 1

    return new_count
