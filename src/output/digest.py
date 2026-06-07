"""Structured daily digest output formatter."""

from datetime import datetime, timezone
from src.config_loader import load_output_config


def format_duration(seconds):
    if not seconds:
        return "N/A"
    h, r = divmod(int(seconds), 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h{m:02d}m"
    return f"{m}m{s:02d}s"


def format_views(n):
    if not n:
        return "N/A"
    n = int(n)
    if n >= 1000000:
        return f"{n/1000000:.1f}M"
    if n >= 1000:
        return f"{n/1000:.1f}K"
    return str(n)


def get_video_icon(video):
    fmt = (video.get("format", "") or "").lower()
    title = (video.get("title", "") or "").lower()
    if "documentary" in title or "story of" in title:
        return "🎬"
    if fmt in ("lecture", "course") or "lecture" in title:
        return "📖"
    return "▶️"


def _compute_age_days(video):
    """Compute age in days from upload_date."""
    upload_date = video.get("upload_date", "")
    if not upload_date or len(upload_date) < 8:
        return None
    try:
        dt = datetime.strptime(upload_date[:8], "%Y%m%d").replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).days
    except:
        return None


def build_digest(videos, date_str=None):
    """
    Build a structured daily digest message from ranked videos.

    videos: list of video dicts with _scores, MMR-reranked.
    Returns a Telegram-friendly Markdown string.
    """
    if date_str is None:
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

    output_config = load_output_config()

    lines = []
    lines.append(f"📡 **CS/数学视频 Digest — {date_str}**")
    lines.append("")

    if not videos:
        lines.append("😴 今天没有发现符合条件的视频，下次再看看吧~")
        return "\n".join(lines)

    # Phase 1: Simple flat list with category labels based on age
    # (Phase 2 will add LLM-based sectioning)
    lines.append(f"**🏆 今日推荐 TOP {min(len(videos), output_config.get('top_n', 8))}**")
    lines.append("")

    for i, v in enumerate(videos[: output_config.get("top_n", 8)], 1):
        title = v.get("title", "Unknown")
        channel = v.get("channel_title", "Unknown")
        duration = format_duration(v.get("duration"))
        views = format_views(v.get("view_count"))
        vid = v.get("video_id", "")

        # Quality badges
        final_score = v.get("_scores", {}).get("final", 0)
        badges = []
        if final_score >= 0.6:
            badges.append("🔥")
        elif final_score >= 0.4:
            badges.append("⭐")

        # Age badge
        age = _compute_age_days(v)
        if age is not None and age <= 30:
            badges.append("🆕")

        icon = get_video_icon(v)
        badge_str = " ".join(badges)

        lines.append(f"  #{i}  {badge_str}")
        lines.append(f"  {icon} **{title}**")
        lines.append(f"  🎬 {channel}  |  ⏱ {duration}  |  👁 {views}")
        lines.append(f"  🔗 https://youtube.com/watch?v={vid}")
        lines.append("")

    lines.append("💡 回复 **#编号** 或粘贴链接，我来搬运到B站")
    return "\n".join(lines)
