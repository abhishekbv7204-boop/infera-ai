import asyncio, sys
sys.path.insert(0, r'c:\Users\user\Downloads\cognivueAI_project\backend')
from app.ai.provider import get_ai_provider
from app.core.config import settings

print('settings.AI_PROVIDER:', settings.AI_PROVIDER)
print('settings.GEMINI_MODEL:', settings.GEMINI_MODEL)
print('settings.GEMINI_API_KEY present:', bool(settings.GEMINI_API_KEY))

provider = get_ai_provider()
print(f'Active Provider: {type(provider).__name__}')
res = asyncio.run(provider.generate('Hello Gemini, please reply with: INFERA_ONLINE'))
print('RESPONSE:', res)
