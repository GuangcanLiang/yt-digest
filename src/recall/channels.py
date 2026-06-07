"""Recall videos from seed channels."""

from src.config_loader import load_channels
from src.database import store
from src.recall.base import search_yt

# Videos per tier
LIMIT_BY_TIER = {
    "tier1": 5,
    "tier2": 3,
    "tier3": 2,
}


def recall_from_channels(db_conn, limit_per_channel: int | None = None) -> list[tuple[bool, str]]:
    """Discover recent videos from configured seed channels.

    For each channel in tier1/tier2/tier3, searches for the channel's
    most recent uploads and upserts them into the database.

    Returns:
        List of (is_new, video_id) tuples.
    """
    channels = load_channels()
    results: list[tuple[bool, str]] = []

    for tier_key in ("tier1", "tier2", "tier3"):
        tier_channels = channels.get(tier_key, [])
        limit = limit_per_channel or LIMIT_BY_TIER.get(tier_key, 3)

        for channel in tier_channels:
            channel_name = channel.get("name", "")
            if not channel_name:
                continue

            # Search for the channel's recent uploads using yt-dlp
            # yt-dlp's ytsearch supports "channel:name" syntax or we just
            # use the channel name as the query.  Alternatively we can
            # search with the handle directly.
            query = channel_name
            videos = search_yt(query, limit=limit)

            for item in videos:
                video_id = item.get("id")
                if not video_id:
                    continue

                data = {
                    "video_id": video_id,
                    "title": item.get("title", ""),
                    "description": (item.get("description", "") or "")[:2000],
                    "channel_id": item.get("channel_id", "") or item.get("uploader_id", ""),
                    "channel_title": item.get("channel", "") or item.get("uploader", "") or channel_name,
                    "channel_url": item.get("channel_url", "") or channel.get("url", ""),
                    "duration": item.get("duration", 0) or 0,
                    "view_count": item.get("view_count", 0) or 0,
                    "upload_date": item.get("upload_date", "") or "",
                    "thumb_url": item.get("thumbnail", "") or "",
                    "source": "channel",
                    "source_channel": channel_name,
                }
                is_new = store.upsert_video(db_conn, data)
                results.append((is_new, video_id))

    return results
