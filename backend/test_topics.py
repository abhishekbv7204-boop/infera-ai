from app.core.database import SessionLocal
from app.models.domain import Document
from app.services.topic_extractor import TopicExtractor

db = SessionLocal()
doc = db.query(Document).filter(Document.storage_path.like("%CN-notes%")).first()
if doc:
    print(f"Testing on Document ID: {doc.id}, file: {doc.file_name}")
    res = TopicExtractor.extract_topics_for_document(db, doc.id, force=True)
    print("Course Title:", res["course_title"])
    print("Total Topics:", res["total_topics"])
    print("Modules:", list(res["modules"].keys()))
    for mod, topics in res["modules"].items():
        print(f"\n-- {mod} ({len(topics)} topics) --")
        for t in topics:
            print(f"   [{t['page_range']}] {t['topic_id']}: {t['title']} ({t['visual_type']}) | Est: {t['estimated_learning_time']}")
else:
    print("Doc not found")
