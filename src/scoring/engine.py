import math
from datetime import datetime, timezone
from src.config_loader import (
    load_scoring_weights, load_freshness_params,
    load_engagement_params, load_duration_params, get_min_score
)
from src.database import store


def compute_channel_score(channel_name: str) -> float:
    """Rate channel authority based on tier."""
    from src.config_loader import load_channels
    channels = load_channels()
    for tier_name in ["tier1", "tier2", "tier3"]:
        for ch in channels.get(tier_name, []):
            if ch["name"].lower() in channel_name.lower() or channel_name.lower() in ch["name"].lower():
                if tier_name == "tier1":
                    return 1.0
                elif tier_name == "tier2":
                    return 0.7
                else:
                    return 0.4
    return 0.2  # unknown channel


def compute_engagement_score(video: dict) -> float:
    """Compute normalized engagement score from likes, comments, velocity."""
    params = load_engagement_params()
    views = video.get("view_count", 0) or 0
    likes = video.get("like_count", 0) or 0
    comments = video.get("comment_count", 0) or 0

    # Upload age in days
    upload_date = video.get("upload_date", "")
    age_days = 1
    if upload_date and len(upload_date) >= 8:
        try:
            dt = datetime.strptime(upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
            age_days = max(1, (datetime.now(timezone.utc) - dt).days)
        except:
            pass

    like_ratio = likes / max(views, 1)
    comment_ratio = comments / max(views, 1)
    velocity = math.log1p(views) / math.log1p(age_days)

    score = (
        params["like_ratio_weight"] * min(like_ratio / params["like_ratio_target"], 1.0) +
        params["comment_ratio_weight"] * min(comment_ratio / params["comment_ratio_target"], 1.0) +
        params["velocity_weight"] * min(velocity / params["velocity_target"], 1.0)
    )
    return min(score, 1.0)


def compute_freshness_score(upload_date: str) -> float:
    """Compute freshness bonus (no penalty for old, small boost for new)."""
    params = load_freshness_params()
    if not upload_date or len(upload_date) < 8:
        return 0.0
    try:
        dt = datetime.strptime(upload_date[:8], "%Y%m%d").replace(tzinfo=timezone.utc)
    except:
        return 0.0
    age_days = (datetime.now(timezone.utc) - dt).days

    if age_days <= params["new_threshold"]:       # < 30 days
        return 0.3
    elif age_days <= params["recent_threshold"]:  # 30-180 days
        return 0.2
    elif age_days <= params["old_threshold"]:     # 180-730 days
        return 0.1
    return 0.0  # older than 2 years


def compute_relevance_score(video: dict) -> float:
    """Check if title/desc contains CS/Math keywords."""
    text = (video.get("title", "") + " " + (video.get("description", "") or "")).lower()
    cs_keywords = [
        "computer", "programming", "algorithm", "data structure", "software",
        "code", "coding", "compiler", "operating system", "network", "database",
        "machine learning", "deep learning", "artificial intelligence",
        "c++", "python", "rust", "java", "javascript", "typescript",
        "mathematics", "math", "linear algebra", "calculus", "probability",
        "statistics", "number theory", "topology", "geometry", "algebra",
        "lecture", "course", "tutorial", "lesson", "class",
        "documentary", "explained", "science", "engineering",
        "architecture", "security", "cryptography", "physics",
        "操作系统", "计算机", "算法", "数据结构", "编程", "数学", "线性代数",
    ]
    matches = sum(1 for kw in cs_keywords if kw in text)
    return min(matches / 8.0, 1.0)


def compute_duration_score(duration: int) -> float:
    """Score based on video duration."""
    params = load_duration_params()
    if duration < params["min"] or duration > params["max"]:
        return 0.0
    if params["ideal_min"] <= duration <= params["ideal_max"]:
        return 1.0
    if duration < params["ideal_min"]:
        return 0.5 + 0.5 * (duration - params["min"]) / (params["ideal_min"] - params["min"])
    return 0.5 + 0.5 * (params["max"] - duration) / (params["max"] - params["ideal_max"])


def compute_llm_quality(video: dict) -> float:
    """Return stored LLM quality score, or default."""
    return video.get("quality_score", 0.0) / 10.0  # normalized to 0-1


def score_video(video: dict, channel_score: float | None = None) -> dict:
    """Compute all score components and final score."""
    weights = load_scoring_weights()

    cs = channel_score if channel_score is not None else compute_channel_score(video.get("channel_title", ""))
    es = compute_engagement_score(video)
    fs = compute_freshness_score(video.get("upload_date", ""))
    rs = compute_relevance_score(video)
    ds = compute_duration_score(video.get("duration", 0))
    qs = compute_llm_quality(video)

    # If no LLM quality yet, blend channel + engagement as proxy
    if qs == 0:
        qs = 0.3 * cs + 0.3 * es + 0.2 * ds + 0.2 * fs

    final = (
        weights["content_quality"] * qs +
        weights["channel_authority"] * cs +
        weights["engagement_quality"] * es +
        weights["freshness"] * fs +
        weights["diversity"] * ds +
        weights["relevance"] * rs
    )

    return {
        "channel": cs,
        "engagement": es,
        "freshness": fs,
        "relevance": rs,
        "duration": ds,
        "quality": qs,
        "final": final,
    }


def score_candidates(db_conn, videos: list) -> list:
    """Score a list of video dicts, save to DB, return scored list sorted."""
    results = []
    for v in videos:
        scores = score_video(v)
        store.save_score(db_conn, v["video_id"],
            {"channel": scores["channel"], "engagement": scores["engagement"],
             "freshness": scores["freshness"], "relevance": scores["relevance"],
             "diversity": scores["duration"], "final": scores["final"]})
        v["_scores"] = scores
        results.append(v)

    min_score = get_min_score() / 100.0  # config is in 0-100 scale, scores are 0-1
    results = [r for r in results if r["_scores"]["final"] >= min_score]
    results.sort(key=lambda x: -x["_scores"]["final"])
    return results
