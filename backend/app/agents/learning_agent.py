import json
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.domain import LearningSession, LearningQuiz, Document, DocumentChunk
from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)

class LearningAgent:
    """
    Transforms document and visual evidence into comprehensive educational material:
    summaries, ELI5 simple explanations, technical deep dives, key terminology,
    real-world analogies, learning sequence, and interactive quizzes.
    """

    @staticmethod
    async def generate_learning_package(
        db: Session,
        user_id: str,
        document_id: Optional[str] = None,
        custom_text: Optional[str] = None,
        difficulty: str = "intermediate",
        topic_hint: Optional[str] = None
    ) -> LearningSession:
        source_title = "Uploaded Content"
        source_content = ""

        if document_id:
            doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user_id).first()
            if not doc:
                raise ValueError("Document not found or access denied.")
            source_title = doc.name
            
            # Fetch representative chunks
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).limit(15).all()
            source_content = "\n\n".join([c.content for c in chunks])
        elif custom_text:
            source_content = custom_text
            source_title = topic_hint or "Custom Topic"

        if not source_content.strip():
            raise ValueError("No content available to generate learning material.")

        truncated_context = source_content[:10000]

        prompt = f"""You are Infera's Master Educator and Curriculum Architect.
Your task is to transform the provided source document evidence into an exceptional educational module.

Difficulty Level: {difficulty.upper()}
Topic: {source_title}

SOURCE EVIDENCE:
{truncated_context}

Output strictly valid JSON matching this schema:
{{
  "title": "A clear, compelling title for this learning module",
  "summary": "Concise executive overview of the concept (2-3 sentences)",
  "simple_explanation": "Simple, intuitive explanation suitable for beginners (ELI5 style with vivid intuition)",
  "deep_dive": "Rigorous, structured technical explanation covering mechanisms, architecture, or details",
  "key_terms": [
    {{"term": "Term 1", "definition": "Clear concise definition grounded in the document"}},
    {{"term": "Term 2", "definition": "Clear concise definition"}}
  ],
  "real_world_examples": [
    "Practical real-world scenario illustrating this concept 1",
    "Practical scenario 2"
  ],
  "learning_sequence": [
    "1. Foundation: ...",
    "2. Core Mechanism: ...",
    "3. Practical Application: ...",
    "4. Edge Cases and Governance: ..."
  ],
  "quizzes": [
    {{
      "question": "Clear question testing conceptual understanding?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "Why Option A is correct based on the source text."
    }},
    {{
      "question": "Second test question?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 1,
      "explanation": "Why Option B is correct."
    }},
    {{
      "question": "Third test question?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 2,
      "explanation": "Why Option C is correct."
    }}
  ]
}}
Do not include any conversational filler or markdown code blocks before or after the JSON.
"""
        provider = get_ai_provider()
        raw_res = await provider.generate_text(prompt)

        # Parse JSON safely
        clean_json = raw_res.strip()
        if clean_json.startswith("```"):
            lines = clean_json.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            clean_json = "\n".join(lines).strip()

        try:
            data = json.loads(clean_json)
        except Exception as e:
            logger.warning(f"Failed to parse AI JSON response: {e}, falling back to deterministic synthesis.")
            data = {
                "title": f"Study Guide: {source_title}",
                "summary": f"Core study guide covering {source_title}.",
                "simple_explanation": f"This material explains the essential concepts of {source_title} in simple terms.",
                "deep_dive": f"Detailed examination of {source_title}:\n" + source_content[:1500],
                "key_terms": [
                    {"term": "Core Concept", "definition": "The primary principle established in this document."}
                ],
                "real_world_examples": [f"Applying {source_title} in practice."],
                "learning_sequence": ["1. Understand Fundamentals", "2. Review Key Clauses", "3. Test Understanding"],
                "quizzes": [
                    {
                        "question": f"What is the main subject covered in {source_title}?",
                        "options": [source_title, "Unrelated topic", "General reference", "None of the above"],
                        "correct_index": 0,
                        "explanation": f"The document specifically details {source_title}."
                    }
                ]
            }

        # Save session to DB
        session = LearningSession(
            user_id=user_id,
            document_id=document_id,
            title=data.get("title", source_title),
            difficulty=difficulty,
            summary=data.get("summary", ""),
            simple_explanation=data.get("simple_explanation", ""),
            deep_dive=data.get("deep_dive", ""),
            key_terms=data.get("key_terms", []),
            real_world_examples=data.get("real_world_examples", []),
            learning_sequence=data.get("learning_sequence", [])
        )
        db.add(session)
        db.flush()

        # Save quizzes
        for q in data.get("quizzes", []):
            quiz = LearningQuiz(
                session_id=session.id,
                question=q.get("question", ""),
                options=q.get("options", ["A", "B", "C", "D"]),
                correct_index=q.get("correct_index", 0),
                explanation=q.get("explanation", "")
            )
            db.add(quiz)

        db.commit()
        db.refresh(session)
        return session
