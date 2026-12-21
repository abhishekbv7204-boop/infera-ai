import asyncio
import logging
from typing import List, Dict, Any
import httpx

logger = logging.getLogger(__name__)

# Ensure youtubesearchpython is compatible with modern httpx (>=0.28)
try:
    import youtubesearchpython.core.requests as yt_req
    def _patched_sync_post(self):
        return httpx.post(
            self.url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            json=self.data,
            timeout=8.0
        )
    yt_req.RequestCore.syncPostRequest = _patched_sync_post
except Exception as e:
    logger.debug(f"youtubesearchpython patch initialization: {e}")


def _search_youtube_sync(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Synchronous YouTube search execution with youtubesearchpython."""
    try:
        from youtubesearchpython import VideosSearch
        
        # Clean query and prioritize technical/educational content
        clean_query = query.strip()
        if not clean_query:
            return []
            
        searcher = VideosSearch(clean_query, limit=max_results)
        raw_result = searcher.result()
        
        results = []
        video_items = raw_result.get("result", []) if isinstance(raw_result, dict) else []
        for item in video_items[:max_results]:
            title = item.get("title", "").strip()
            
            channel_info = item.get("channel", {})
            channel_name = channel_info.get("name", "YouTube") if isinstance(channel_info, dict) else "YouTube"
            
            duration = item.get("duration", "N/A") or "N/A"
            link = item.get("link", "")
            
            # Extract highest-resolution thumbnail available
            thumbnails = item.get("thumbnails", [])
            thumbnail_url = ""
            if isinstance(thumbnails, list) and len(thumbnails) > 0:
                thumbnail_url = thumbnails[-1].get("url", "")
                
            if title and link:
                results.append({
                    "title": title,
                    "channel": channel_name,
                    "duration": duration,
                    "thumbnail": thumbnail_url,
                    "url": link
                })
        return results
    except Exception as exc:
        logger.warning(f"YouTube search failed for query '{query}': {exc}")
        return []


async def search_youtube_videos(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """
    Search YouTube videos dynamically for the given query.
    Targeted towards technical, architectural, and educational topics.
    Runs asynchronously in thread pool to prevent blocking. Gracefully returns [] on failure.
    """
    if not query or not query.strip():
        return []
    try:
        return await asyncio.to_thread(_search_youtube_sync, query, max_results)
    except Exception as exc:
        logger.warning(f"Async YouTube search wrapper failed: {exc}")
        return []
