import os
import logging
from typing import List, Dict, Any, Optional
import httpx
from sqlalchemy.orm import Session
from app.models.domain import ExternalRecommendation

logger = logging.getLogger(__name__)

class YouTubeResearchAgent:
    """
    Finds verified educational videos relevant to document concepts.
    Dual-engine:
    1. If YOUTUBE_API_KEY is present: Uses official Google YouTube Data API v3.
    2. If YOUTUBE_API_KEY is missing (Zero-API mode): Uses DuckDuckGo video search
       to fetch authentic YouTube video URLs, thumbnails, and channel titles with $0 cost.
    """

    @staticmethod
    def _search_duckduckgo_videos(query: str, max_results: int = 6) -> List[Dict[str, Any]]:
        results = []
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                raw = list(ddgs.videos(f"site:youtube.com {query}", max_results=max_results))
                for item in raw:
                    if not isinstance(item, dict):
                        continue
                    url = item.get("content") or item.get("url") or ""
                    if "youtube.com/watch" in url or "youtu.be/" in url:
                        imgs = item.get("images")
                        img_large = imgs.get("large") if isinstance(imgs, dict) else None
                        title_val = item.get("title")
                        channel_val = item.get("publisher")
                        dur_val = item.get("duration")
                        results.append({
                            "title": title_val if isinstance(title_val, str) else "Educational Video",
                            "url": url,
                            "thumbnail_url": img_large if isinstance(img_large, str) else "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=600&auto=format&fit=crop&q=80",
                            "channel": channel_val if isinstance(channel_val, str) else "YouTube Educator",
                            "duration": dur_val if isinstance(dur_val, str) else "N/A",
                            "relevance_explanation": f"Recommended video covering '{query}' retrieved via open video indexing."
                        })
        except Exception as e:
            logger.warning(f"DuckDuckGo video search error: {e}")
            # Fallback direct search link
            safe_q = query.replace(" ", "+")
            results.append({
                "title": f"Explore '{query}' on YouTube",
                "url": f"https://www.youtube.com/results?search_query={safe_q}",
                "thumbnail_url": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=600&auto=format&fit=crop&q=80",
                "channel": "YouTube Search",
                "duration": "Playlist / Search",
                "relevance_explanation": f"Direct educational search link for '{query}'."
            })
        return results

    @staticmethod
    async def _search_official_youtube_api(api_key: str, query: str, max_results: int = 6) -> List[Dict[str, Any]]:
        results = []
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    "https://www.googleapis.com/youtube/v3/search",
                    params={
                        "part": "snippet",
                        "q": query,
                        "type": "video",
                        "maxResults": max_results,
                        "key": api_key,
                        "relevanceLanguage": "en"
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    for item in data.get("items", []):
                        vid_id = item["id"].get("videoId")
                        snippet = item.get("snippet", {})
                        if vid_id:
                            thumbs = snippet.get("thumbnails", {})
                            thumb_url = thumbs.get("high", {}).get("url") or thumbs.get("medium", {}).get("url")
                            results.append({
                                "title": snippet.get("title", "Video"),
                                "url": f"https://www.youtube.com/watch?v={vid_id}",
                                "thumbnail_url": thumb_url,
                                "channel": snippet.get("channelTitle", "YouTube"),
                                "duration": "Standard",
                                "relevance_explanation": f"Directly matched topic '{query}' via official YouTube API."
                            })
                else:
                    logger.warning(f"YouTube API returned status {res.status_code}, falling back to DuckDuckGo.")
                    return YouTubeResearchAgent._search_duckduckgo_videos(query, max_results)
        except Exception as e:
            logger.warning(f"YouTube official API call failed: {e}, falling back.")
            return YouTubeResearchAgent._search_duckduckgo_videos(query, max_results)
        return results

    @staticmethod
    async def get_recommended_videos(
        db: Session,
        topic: str,
        document_id: Optional[str] = None,
        difficulty: str = "all",
        max_results: int = 6
    ) -> List[Dict[str, Any]]:
        # Check cache in DB first
        cached = db.query(ExternalRecommendation).filter(
            ExternalRecommendation.topic == topic
        ).limit(max_results).all()

        if cached and len(cached) >= 3:
            return [
                {
                    "title": c.title,
                    "url": c.url,
                    "thumbnail_url": c.thumbnail_url,
                    "channel": c.channel,
                    "duration": c.duration,
                    "relevance_explanation": c.relevance_explanation,
                    "difficulty": c.difficulty
                }
                for c in cached
            ]

        api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
        if api_key:
            videos = await YouTubeResearchAgent._search_official_youtube_api(api_key, topic, max_results)
        else:
            videos = YouTubeResearchAgent._search_duckduckgo_videos(topic, max_results)

        # Cache results into DB
        for v in videos:
            rec = ExternalRecommendation(
                document_id=document_id,
                topic=topic,
                title=v["title"],
                url=v["url"],
                thumbnail_url=v.get("thumbnail_url"),
                channel=v.get("channel"),
                duration=v.get("duration"),
                relevance_explanation=v.get("relevance_explanation"),
                difficulty=difficulty
            )
            db.add(rec)
        db.commit()

        return videos
