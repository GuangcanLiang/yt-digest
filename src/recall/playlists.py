"""Recall videos from YouTube playlists."""

from src.config_loader import load_channels
from src.database import store
from src.recall.base import get_playlist_videos


def recall_from_playlists(db_conn) -> int:
    """Discover videos from playlists defined in channel configuration.

    Looks for a 'playlists' key inside the channels config.  Each playlist
    entry should have at minimum a 'url' or 'id' field.  Fetches up to 20
    videos per playlist and upserts them with source='playlist'.

    Returns:
        Count of newly added videos.
    """
    channels = load_channels()
    playlists = channels.get("playlists", [])
    if not playlists:
        return 0

    new_count = 0

    for entry in playlists:
        # Extract playlist ID from url or direct id field
        playlist_url = entry.get("url", "")
        playlist_id = entry.get("id", "")

        if not playlist_id and playlist_url:
            # Parse from URL: https://youtube.com/playlist?list=PLAYLIST_ID
            from urllib.parse import parse_qs, urlparse
            parsed = urlparse(playlist_url)
            qs = parse_qs(parsed.query)
            playlist_id = qs.get("list", [None])[0]

        if not playlist_id:
            continue

        videos = get_playlist_videos(playlist_id, limit=20)

        for item in videos:
            video_id = item.get("id")
            if not video_id:
                continue

            channel_name = item.get("channel", "") or item.get("uploader", "") or entry.get("name", "")

            data = {
                "video_id": video_id,
                "title": item.get("title", ""),
                "description": (item.get("description", "") or "")[:2000],
                "channel_id": item.get("channel_id", "") or item.get("uploader_id", ""),
                "channel_title": channel_name,
                "channel_url": item.get("channel_url", "") or "",
                "duration": item.get("duration", 0) or 0,
                "view_count": item.get("view_count", 0) or 0,
                "upload_date": item.get("upload_date", "") or "",
                "thumb_url": item.get("thumbnail", "") or "",
                "source": "playlist",
                "source_channel": channel_name,
            }
            is_new = store.upsert_video(db_conn, data)
            if is_new:
                new_count += 1

    return new_count
