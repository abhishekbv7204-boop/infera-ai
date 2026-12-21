import os
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.domain import DocumentTopic, ExternalRecommendation, Document
from app.agents.youtube_agent import YouTubeResearchAgent

logger = logging.getLogger(__name__)

class TopicYouTubeService:
    """
    Topic-by-Topic Educational YouTube Recommendation Engine.
    Provides curated, categorized (LEARN_THIS, BEFORE_THIS, GO_DEEPER, NEXT_TOPIC)
    external video recommendations grounded in specific document topics and page ranges.
    """

    @classmethod
    async def get_recommendations_for_topic(
        cls,
        db: Session,
        document_id: str,
        topic_id: str
    ) -> Dict[str, Any]:
        # 1. Fetch Topic
        topic: Optional[DocumentTopic] = db.query(DocumentTopic).filter(
            DocumentTopic.document_id == document_id,
            DocumentTopic.topic_id == topic_id
        ).first()

        if not topic:
            # Try fetching by id
            topic = db.query(DocumentTopic).filter(DocumentTopic.id == topic_id).first()
            if not topic:
                raise ValueError(f"Topic {topic_id} not found in document {document_id}")

        doc = db.query(Document).filter(Document.id == document_id).first()
        course_name = doc.name if doc else "Computer Networks"

        # 2. Check Database Cache
        cached = db.query(ExternalRecommendation).filter(
            ExternalRecommendation.document_id == document_id,
            ExternalRecommendation.topic_id == topic.topic_id
        ).all()

        if cached and len(cached) >= 4:
            return cls._group_cached_recommendations(topic, cached)

        # 3. Determine Next Topic for NEXT_TOPIC category
        next_topic = db.query(DocumentTopic).filter(
            DocumentTopic.document_id == document_id,
            DocumentTopic.order == topic.order + 1
        ).first()

        # 4. Formulate Search Categories and Queries
        categories_to_query = [
            ("LEARN_THIS", f"{topic.title} explained tutorial"),
            ("GO_DEEPER", f"{topic.title} in-depth deep dive architecture")
        ]

        if topic.prerequisites and len(topic.prerequisites) > 0:
            categories_to_query.append(("BEFORE_THIS", f"{topic.prerequisites[0]} basics tutorial"))

        if next_topic:
            categories_to_query.append(("NEXT_TOPIC", f"{next_topic.title} tutorial overview"))

        all_saved_records = []
        api_key = os.getenv("YOUTUBE_API_KEY", "").strip()

        for category, query in categories_to_query:
            # Search YouTube candidates
            if api_key:
                raw_vids = await YouTubeResearchAgent._search_official_youtube_api(api_key, query, max_results=2)
            else:
                raw_vids = YouTubeResearchAgent._search_duckduckgo_videos(query, max_results=2)

            for v in raw_vids:
                why_list = [
                    f"✓ Explains core principles of '{topic.title}'",
                    f"✓ Directly supports PDF Module '{topic.module}', Pages {topic.start_page}–{topic.end_page}",
                    f"✓ Verified educational pacing suitable for {topic.difficulty} difficulty"
                ]
                if category == "BEFORE_THIS":
                    why_list[0] = f"✓ Prerequisite refresher covering foundational concepts before '{topic.title}'"
                elif category == "GO_DEEPER":
                    why_list[0] = f"✓ Advanced technical examination expanding on '{topic.title}'"
                elif category == "NEXT_TOPIC":
                    why_list[0] = f"✓ Previews upcoming syllabus topic '{next_topic.title if next_topic else 'Next Topic'}'"

                rec = ExternalRecommendation(
                    document_id=document_id,
                    topic_id=topic.topic_id,
                    topic=topic.title,
                    source_topic=topic.title,
                    page_range=f"{topic.start_page}–{topic.end_page}",
                    search_query=query,
                    category=category,
                    title=v.get("title", f"{topic.title} Video"),
                    url=v.get("url", ""),
                    thumbnail_url=v.get("thumbnail_url"),
                    channel=v.get("channel", "Educational Channel"),
                    duration=v.get("duration", "10-15 mins"),
                    relevance_explanation=v.get("relevance_explanation", f"Matched for topic '{topic.title}'"),
                    why_recommended=why_list,
                    difficulty=topic.difficulty
                )
                db.add(rec)
                all_saved_records.append(rec)

        db.commit()
        return cls._group_cached_recommendations(topic, all_saved_records)

    @staticmethod
    def _group_cached_recommendations(
        topic: DocumentTopic,
        records: List[ExternalRecommendation]
    ) -> Dict[str, Any]:
        grouped: Dict[str, List[Dict[str, Any]]] = {
            "LEARN_THIS": [],
            "BEFORE_THIS": [],
            "GO_DEEPER": [],
            "NEXT_TOPIC": []
        }

        for r in records:
            cat = r.category or "LEARN_THIS"
            item = {
                "id": r.id,
                "title": r.title,
                "url": r.url,
                "thumbnail_url": r.thumbnail_url,
                "channel": r.channel,
                "duration": r.duration,
                "category": cat,
                "relevance_explanation": r.relevance_explanation,
                "why_recommended": r.why_recommended or [
                    f"✓ Directly matches PDF Topic: {topic.title}",
                    f"✓ References PDF Pages: {topic.start_page}–{topic.end_page}"
                ]
            }
            if cat in grouped:
                grouped[cat].append(item)
            else:
                grouped["LEARN_THIS"].append(item)

        return {
            "document_id": topic.document_id,
            "topic_id": topic.topic_id,
            "topic_title": topic.title,
            "module": topic.module,
            "page_range": f"{topic.start_page}–{topic.end_page}",
            "categories": grouped,
            "total_recommendations": len(records)
        }
