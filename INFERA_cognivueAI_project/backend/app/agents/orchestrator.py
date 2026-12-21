import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.domain import Document
from app.agents.council import CouncilAgent
from app.agents.learning_agent import LearningAgent
from app.agents.youtube_agent import YouTubeResearchAgent
from app.services.ocr_service import OCRSpatialService
from app.retrieval.hybrid import HybridRetriever

logger = logging.getLogger(__name__)

class AgentOrchestrator:
    """
    Central Orchestrator coordinating task-based routing across all agents:
    - 3-Agent Deliberative Council (Auditor, Strategist, Operator)
    - Learning Agent
    - YouTube Research Agent
    - OCR & Vision Agent
    - RAG Hybrid Retrieval Agent
    """

    @staticmethod
    async def route_task(
        task_type: str,
        db: Session,
        user_id: str,
        payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Routes the user's intent to the designated agent without invoking unnecessary models.
        """
        logger.info(f"Orchestrator routing task: {task_type} for user: {user_id}")

        if task_type == "council_debate":
            document_id = payload.get("document_id")
            if not document_id:
                raise ValueError("document_id is required for Council Debate.")
            doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user_id).first()
            if not doc:
                raise ValueError("Document not found or access denied.")
            
            council = CouncilAgent()
            debate_result = await council.simulate_debate(document_id=doc.id, db=db)
            return {"task": task_type, "status": "completed", "result": debate_result}

        elif task_type == "learn":
            document_id = payload.get("document_id")
            custom_text = payload.get("custom_text")
            difficulty = payload.get("difficulty", "intermediate")
            topic_hint = payload.get("topic_hint")
            
            session = await LearningAgent.generate_learning_package(
                db=db,
                user_id=user_id,
                document_id=document_id,
                custom_text=custom_text,
                difficulty=difficulty,
                topic_hint=topic_hint
            )
            return {"task": task_type, "status": "completed", "session_id": session.id, "title": session.title}

        elif task_type == "video_research":
            topic = payload.get("topic", "")
            if not topic:
                raise ValueError("topic is required for video research.")
            difficulty = payload.get("difficulty", "all")
            max_results = payload.get("max_results", 6)
            document_id = payload.get("document_id")

            videos = await YouTubeResearchAgent.get_recommended_videos(
                db=db,
                topic=topic,
                document_id=document_id,
                difficulty=difficulty,
                max_results=max_results
            )
            return {"task": task_type, "status": "completed", "videos": videos}

        elif task_type == "visual_qa":
            document_id = payload.get("document_id")
            question = payload.get("question", "")
            page_number = payload.get("page_number", 1)
            
            doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user_id).first()
            if not doc:
                raise ValueError("Document not found or access denied.")

            qa_res = await OCRSpatialService.ask_visual_question(
                db=db,
                document=doc,
                question=question,
                page_number=page_number
            )
            return {"task": task_type, "status": "completed", "result": qa_res}

        else:
            raise ValueError(f"Unknown task type '{task_type}'. Supported: council_debate, learn, video_research, visual_qa.")
