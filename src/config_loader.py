"""Config loader — loads YAML config files from config/ directory."""

import os
from pathlib import Path
from typing import Any, Dict
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"

# Defaults (overridden by YAML configs)
DEFAULT_SCORING = {
    "content_quality": 0.30,
    "channel_authority": 0.20,
    "engagement_quality": 0.20,
    "freshness": 0.15,
    "diversity": 0.10,
    "relevance": 0.05,
}

DEFAULT_FRESHNESS = {
    "new_threshold": 30,
    "recent_threshold": 180,
    "old_threshold": 730,
    "very_old_threshold": 1825,
}

DEFAULT_DURATION = {
    "min": 480,
    "max": 7200,
    "ideal_min": 900,
    "ideal_max": 3600,
}

DEFAULT_ENGAGEMENT = {
    "like_ratio_weight": 0.50,
    "comment_ratio_weight": 0.30,
    "velocity_weight": 0.20,
    "like_ratio_target": 0.05,
    "comment_ratio_target": 0.01,
    "velocity_target": 5.0,
}

DEFAULT_OUTPUT = {
    "top_n": 8,
    "sections": [
        {"name": "今日新发现", "count": 2, "max_age_days": 7},
        {"name": "优质课程讲座", "count": 2, "formats": ["lecture", "course"]},
        {"name": "精选科普", "count": 2, "formats": ["explainer", "documentary"]},
        {"name": "经典回看", "count": 1, "min_age_days": 180},
        {"name": "小众频道发现", "count": 1, "tiers": [3]},
    ],
}

MIN_SCORE = 15


def _load_yaml(filename: str) -> Dict[str, Any]:
    """Load a YAML file from config directory."""
    path = CONFIG_DIR / filename
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def load_channels() -> Dict[str, list]:
    """Load channel seed list."""
    data = _load_yaml("channels.yaml")
    return data


def load_queries() -> list:
    """Load search queries."""
    data = _load_yaml("queries.yaml")
    return data.get("queries", [])


def load_exclude_keywords() -> list:
    """Load keywords to exclude."""
    data = _load_yaml("queries.yaml")
    return data.get("exclude_keywords", [])


def load_scoring_weights() -> dict:
    """Load scoring weights with defaults."""
    data = _load_yaml("scoring.yaml")
    scoring = data.get("scoring", {})
    weights = dict(DEFAULT_SCORING)
    weights.update(scoring)
    return weights


def load_freshness_params() -> dict:
    """Load freshness parameters."""
    data = _load_yaml("scoring.yaml")
    params = dict(DEFAULT_FRESHNESS)
    params.update(data.get("freshness", {}))
    return params


def load_duration_params() -> dict:
    """Load duration filter parameters."""
    data = _load_yaml("scoring.yaml")
    params = dict(DEFAULT_DURATION)
    params.update(data.get("duration", {}))
    return params


def load_engagement_params() -> dict:
    """Load engagement scoring parameters."""
    data = _load_yaml("scoring.yaml")
    params = dict(DEFAULT_ENGAGEMENT)
    params.update(data.get("engagement", {}))
    return params


def load_output_config() -> dict:
    """Load output/digest configuration."""
    data = _load_yaml("scoring.yaml")
    output = dict(DEFAULT_OUTPUT)
    output.update(data.get("output", {}))
    return output


def get_min_score() -> int:
    data = _load_yaml("scoring.yaml")
    return data.get("min_score", MIN_SCORE)
