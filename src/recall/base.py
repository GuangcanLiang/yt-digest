"""Base recall utilities — YouTube search and metadata via yt-dlp."""

import subprocess
import json


def search_yt(query: str, limit: int = 10) -> list[dict]:
    """Search YouTube using yt-dlp. Returns list of video dicts."""
    try:
        result = subprocess.run(
            ["yt-dlp", f"ytsearch{limit}:{query}", "--flat-playlist", "--dump-json",
             "--no-warnings", "--ignore-errors"],
            capture_output=True, text=True, timeout=60
        )
        items = []
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return items
    except Exception:
        return []


def get_video_details(video_id: str) -> dict | None:
    """Get full metadata for a single video (includes subtitles info)."""
    try:
        result = subprocess.run(
            ["yt-dlp", f"https://youtube.com/watch?v={video_id}",
             "--dump-json", "--no-download", "--no-warnings"],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout.strip())
    except Exception:
        pass
    return None


def get_playlist_videos(playlist_id: str, limit: int = 20) -> list[dict]:
    """Get videos from a YouTube playlist."""
    try:
        result = subprocess.run(
            ["yt-dlp", f"https://youtube.com/playlist?list={playlist_id}",
             "--flat-playlist", "--dump-json", "--no-warnings", "--ignore-errors",
             "--playlist-end", str(limit)],
            capture_output=True, text=True, timeout=60
        )
        items = []
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return items
    except Exception:
        return []


def has_english_subs(info: dict) -> bool:
    """Check if video has English subtitles or automatic captions."""
    subs = info.get("subtitle", {}) or {}
    auto = info.get("automatic_captions", {}) or {}
    for k in list(subs.keys()) + list(auto.keys()):
        if k.startswith("en"):
            return True
    return False
