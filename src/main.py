"""
yt-digest main entry point.

Orchestrates full pipeline: Recall → Score → Rerank → Output.
"""

import sys
import os
from datetime import datetime, timezone

# Ensure project root is on path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.database import store, schema
from src.recall import channels as recall_channels
from src.recall import search as recall_search
from src.recall import playlists as recall_playlists
from src.scoring.engine import score_candidates
from src.diversity.mmr import mmr_rerank
from src.output.digest import build_digest
from src.config_loader import get_min_score


def run_pipeline(verbose: bool = True) -> str:
    """
    Run the full discovery pipeline.
    
    Returns: digest message string.
    """
    start = datetime.now(timezone.utc)
    
    if verbose:
        print(f"📡 yt-digest v0.1.0 — {start.strftime('%Y-%m-%d %H:%M')} UTC", flush=True)
    
    # Step 1: Connect to database
    conn = store.get_conn()
    total_new = 0
    
    try:
        # Step 2: Recall — discover videos from all sources
        if verbose:
            print("\n🔍 Recall phase...", flush=True)
        
        # 2a: Seed channels
        if verbose:
            print("  📺 Scanning seed channels...", flush=True)
        try:
            new_from_channels = recall_channels.recall_from_channels(conn)
            total_new += sum(1 for n in new_from_channels if n[0])  # count is_new=True
            if verbose:
                print(f"     → {len(new_from_channels)} videos found", flush=True)
        except Exception as e:
            if verbose:
                print(f"     ⚠️ Channel recall error: {e}", flush=True)
        
        # 2b: Keyword search
        if verbose:
            print("  🔎 Keyword search...", flush=True)
        try:
            new_from_search = recall_search.recall_from_search(conn)
            total_new += new_from_search
            if verbose:
                print(f"     → {new_from_search} new videos", flush=True)
        except Exception as e:
            if verbose:
                print(f"     ⚠️ Search recall error: {e}", flush=True)
        
        # 2c: Playlists
        if verbose:
            print("  📋 Scanning playlists...", flush=True)
        try:
            recall_playlists.recall_from_playlists(conn)
        except Exception as e:
            if verbose:
                print(f"     ⚠️ Playlist recall error: {e}", flush=True)
        
        # Step 3: Get unscored recent videos
        candidates = store.get_recent_videos(conn, limit=100)
        if verbose:
            print(f"\n📊 Scoring {len(candidates)} candidates...", flush=True)
        
        if not candidates:
            msg = "😴 今天没有发现新的视频，下次再看看吧~"
            if verbose:
                print(f"  {msg}", flush=True)
            return msg
        
        # Step 4: Score all candidates
        scored = score_candidates(conn, candidates)
        if verbose:
            print(f"     → {len(scored)} passed minimum score threshold", flush=True)
        
        # Step 5: MMR diversity reranking
        top_n = 25  # Score extra for diversity filter to pick from
        top_scored = scored[:top_n]
        reranked = mmr_rerank(top_scored, top_n=15)
        if verbose:
            print(f"\n🎯 MMR reranked: {len(reranked)} final picks", flush=True)
        
        # Step 6: Build digest
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        digest = build_digest(reranked, date_str=date_str)
        
        elapsed = (datetime.now(timezone.utc) - start).total_seconds()
        if verbose:
            print(f"\n✅ Pipeline complete in {elapsed:.1f}s", flush=True)
            print(f"   Total new videos discovered: {total_new}", flush=True)
        
        return digest
    
    finally:
        store.close(conn)


def main():
    """CLI entry point."""
    digest = run_pipeline(verbose=True)
    print("\n" + "=" * 60, flush=True)
    print(digest, flush=True)
    print("=" * 60, flush=True)


if __name__ == "__main__":
    main()
