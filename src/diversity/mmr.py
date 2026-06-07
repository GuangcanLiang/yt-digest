def mmr_rerank(videos: list, top_n: int = 8, lambda_: float = 0.6) -> list:
    """
    MMR reranking: balance relevance (score) with diversity (channel/topic).
    lambda_ controls tradeoff (higher = more relevance, lower = more diversity).
    """
    if not videos:
        return []

    selected = []
    remaining = list(videos)

    def similarity(a, b):
        """Compute similarity between two videos (0-1)."""
        s = 0
        # Same channel penalty
        if a.get("channel_title", "").lower() == b.get("channel_title", "").lower():
            s += 0.5
        # Same topic penalty
        if a.get("topic", "") and b.get("topic", "") and a["topic"] == b["topic"]:
            s += 0.3
        # Same format penalty
        if a.get("format", "") and b.get("format", "") and a["format"] == b["format"]:
            s += 0.2
        return s

    # Always pick the first one by score
    selected.append(remaining.pop(0))

    while len(selected) < top_n and remaining:
        best_idx = -1
        best_score = -float("inf")

        for i, candidate in enumerate(remaining):
            relevance = candidate.get("_scores", {}).get("final", 0)
            max_sim = max(similarity(candidate, s) for s in selected) if selected else 0
            mmr_score = lambda_ * relevance - (1 - lambda_) * max_sim

            if mmr_score > best_score:
                best_score = mmr_score
                best_idx = i

        if best_idx >= 0:
            selected.append(remaining.pop(best_idx))
        else:
            break

    # Append any remaining high-score videos if we have room
    if len(selected) < top_n and remaining:
        selected.extend(remaining[:top_n - len(selected)])

    return selected


def cluster_by_channel(videos: list) -> dict:
    """Group videos by channel name."""
    clusters = {}
    for v in videos:
        ch = v.get("channel_title", "Unknown")
        if ch not in clusters:
            clusters[ch] = []
        clusters[ch].append(v)
    return clusters
