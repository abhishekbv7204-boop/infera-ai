import sys
import os

print("--- DIAGNOSTIC CHECK ---")
print("Python executable:", sys.executable)
print("Working directory:", os.getcwd())

sys.path.insert(0, os.getcwd())

# 1. Test backend imports
try:
    from app.main import app
    print("1. Backend import app.main: OK")
except Exception as e:
    print("1. Backend import app.main: FAILED ->", e)

# 2. Test database connection
try:
    from app.core.database import SessionLocal, engine
    from app.models.domain import User, Document, Conversation
    db = SessionLocal()
    user_count = db.query(User).count()
    doc_count = db.query(Document).count()
    conv_count = db.query(Conversation).count()
    print(f"2. Database query: OK (Users: {user_count}, Docs: {doc_count}, Convs: {conv_count})")
    db.close()
except Exception as e:
    print("2. Database query: FAILED ->", e)

# 3. Test Ollama or AI provider
try:
    from app.ai.provider import get_ai_provider
    provider = get_ai_provider()
    print("3. AI Provider instantiated:", type(provider).__name__)
except Exception as e:
    print("3. AI Provider: FAILED ->", e)
