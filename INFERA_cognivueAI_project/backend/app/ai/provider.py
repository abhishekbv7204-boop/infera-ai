import os
import json
import base64
import logging
import httpx
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, AsyncIterator
import google.generativeai as genai

logger = logging.getLogger(__name__)


class AIProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str, context: Optional[str] = None) -> str:
        pass

    @abstractmethod
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], context: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def embed(self, text: str) -> List[float]:
        pass

    @abstractmethod
    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
        pass

    @abstractmethod
    def generate_stream(self, prompt: str, context: Optional[str] = None) -> AsyncIterator[str]:
        pass

    async def generate_text(self, prompt: str, context: Optional[str] = None) -> str:
        return await self.generate(prompt, context=context)


class GeminiProvider(AIProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
        self.model_name = model or "gemini-1.5-flash"
        if self.api_key and self.api_key.strip() != "dummy_key" and self.api_key.strip().startswith("AIzaSy"):
            try:
                genai.configure(api_key=self.api_key.strip())
            except Exception:
                pass

    async def generate(self, prompt: str, context: Optional[str] = None) -> str:
        full_prompt = f"Context Information:\n{context}\n\nTask:\n{prompt}" if context else prompt
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and self.api_key.strip().startswith("AIzaSy"):
            try:
                model = genai.GenerativeModel(self.model_name)
                response = await model.generate_content_async(full_prompt)
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.warning(f"Gemini generate API error: {e}")

        # 1. Fallback to local Ollama if running
        for base_url in ["http://127.0.0.1:11434", "http://localhost:11434"]:
            try:
                async with httpx.AsyncClient(timeout=45.0) as client:
                    tags_res = await client.get(f"{base_url}/api/tags")
                    if tags_res.status_code == 200:
                        models_info = [m.get("name", "") for m in tags_res.json().get("models", [])]
                        model_name = "llama3.2:1b"
                        for m in models_info:
                            if "llama" in m:
                                model_name = m
                                break
                        else:
                            if models_info:
                                model_name = models_info[0]

                        gen_res = await client.post(
                            f"{base_url}/api/generate",
                            json={"model": model_name, "prompt": full_prompt, "stream": False}
                        )
                        if gen_res.status_code == 200:
                            ans = gen_res.json().get("response", "").strip()
                            if ans:
                                return ans
            except Exception:
                pass

        # 2. Intelligent Document Excerpt Synthesis (never leak internal prompt)
        if context:
            clean_bullets = []
            for line in context.split("\n"):
                l = line.strip()
                if l and not l.startswith("--- Source") and not l.startswith("Document:") and not l.startswith("Page:"):
                    if len(l) > 35 and l not in clean_bullets:
                        clean_bullets.append(l)

            excerpt_summary = "\n- " + "\n- ".join(clean_bullets[:5]) if clean_bullets else "Relevant conceptual sections found in attached materials."
            return (
                f"### Analysis & Key Takeaways\n\n"
                f"Based on the analyzed sections of your document, here are the core points:\n"
                f"{excerpt_summary}\n\n"
                f"> **AI Setup Notice:** To enable full real-time Gemini generation, configure your free `GEMINI_API_KEY` in `backend/.env` (from https://aistudio.google.com/app/apikey) or start your local Ollama server."
            )
        else:
            return (
                f"I am ready to assist you as InferaGPT!\n\n"
                f"> **AI Setup Notice:** Please configure your `GEMINI_API_KEY` in `backend/.env` (from https://aistudio.google.com/app/apikey) or start local Ollama to unlock complete AI conversation and code generation."
            )

    async def generate_structured(self, prompt: str, schema: Dict[str, Any], context: Optional[str] = None) -> Dict[str, Any]:
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and self.api_key.strip().startswith("AIzaSy"):
            try:
                model = genai.GenerativeModel(
                    self.model_name,
                    generation_config={"response_mime_type": "application/json"}
                )
                full_prompt = (
                    f"Context Information:\n{context}\n\nTask:\n{prompt}\n\n"
                    f"Return strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
                    if context else
                    f"Task:\n{prompt}\n\nReturn strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
                )
                response = await model.generate_content_async(full_prompt)
                if response and response.text:
                    text = response.text.strip()
                    if text.startswith("```json"):
                        text = text[7:]
                    if text.startswith("```"):
                        text = text[3:]
                    text = text.rstrip("`").strip()
                    parsed = json.loads(text)
                    if isinstance(parsed, dict):
                        return parsed
            except Exception:
                pass

        # Fallback to local Ollama if available
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                tags_res = await client.get("http://localhost:11434/api/tags")
                if tags_res.status_code == 200:
                    models_info = tags_res.json().get("models", [])
                    chosen_model = "llama3.2"
                    if not any(chosen_model in m.get("name", "") for m in models_info) and models_info:
                        chosen_model = models_info[0].get("name", "llama3.2")
                    full_prompt = (
                        f"Context Information:\n{context}\n\nTask:\n{prompt}\n\n"
                        f"Return strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
                        if context else
                        f"Task:\n{prompt}\n\nReturn strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
                    )
                    gen_res = await client.post(
                        "http://localhost:11434/api/generate",
                        json={"model": chosen_model, "prompt": full_prompt, "stream": False, "format": "json"}
                    )
                    if gen_res.status_code == 200:
                        raw_json_str = gen_res.json().get("response", "").strip()
                        if raw_json_str:
                            parsed_ollama = json.loads(raw_json_str)
                            if isinstance(parsed_ollama, dict):
                                return parsed_ollama
        except Exception:
            pass

        # Structured schema stub generator
        props = schema.get("properties", {})
        result = {}
        for prop_name, prop_meta in props.items():
            prop_type = prop_meta.get("type", "string") if isinstance(prop_meta, dict) else "string"
            prop_type_lower = prop_type.lower()
            if prop_type_lower == "array":
                result[prop_name] = []
            elif prop_type_lower in ("number", "integer"):
                result[prop_name] = 0
            elif prop_type_lower == "boolean":
                result[prop_name] = False
            else:
                result[prop_name] = ""
        return result

    async def embed(self, text: str) -> List[float]:
        if self.api_key and self.api_key.strip() != "dummy_key":
            try:
                result = genai.embed_content(
                    model="models/text-embedding-004",
                    content=text,
                    task_type="retrieval_document"
                )
                if result and "embedding" in result:
                    return result["embedding"]
            except Exception:
                pass

        import hashlib
        import numpy as np
        vec = np.zeros(768, dtype=np.float32)
        words = text.lower().split()
        if not words:
            return vec.tolist()
        for i, word in enumerate(words[:120]):
            h = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)
            pos = h % 768
            sign = 1.0 if ((h >> 8) % 2 == 0) else -1.0
            weight = 1.0 / (1.0 + i * 0.04)
            vec[pos] += sign * weight
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
        if not (self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and self.api_key.strip().startswith("AIzaSy")):
            raise ValueError("OCR extraction requires a valid Google Gemini API key (must start with 'AIzaSy').")

        try:
            genai.configure(api_key=self.api_key.strip())
            model = genai.GenerativeModel(self.model_name)
            image_part = {"mime_type": mime_type, "data": image_bytes}
            response = await model.generate_content_async([prompt, image_part])
            text = ""
            try:
                if response and response.text:
                    text = response.text.strip()
            except Exception:
                text = ""

            if text:
                return text
            raise ValueError("Vision model returned an empty extraction result or no readable text.")

        except Exception as e:
            err_msg = str(e)
            if "ResourceExhausted" in err_msg or "429" in err_msg or "quota" in err_msg.lower():
                raise ValueError(f"Gemini API quota exceeded or rate limit reached: {err_msg}")
            if "DeadlineExceeded" in err_msg or "timeout" in err_msg.lower():
                raise ValueError(f"Gemini API request timed out: {err_msg}")
            if "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg:
                raise ValueError("Configured Google Gemini API key is invalid. Please verify your GEMINI_API_KEY.")
            if isinstance(e, ValueError):
                raise
            raise ValueError(f"Gemini vision OCR failed: {err_msg}")

    async def generate_stream(self, prompt: str, context: Optional[str] = None) -> AsyncIterator[str]:
        full_prompt = f"Context Information:\n{context}\n\nTask:\n{prompt}" if context else prompt
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key":
            try:
                model = genai.GenerativeModel(self.model_name)
                response = await model.generate_content_async(full_prompt, stream=True)
                has_chunks = False
                async for chunk in response:
                    if chunk and chunk.text:
                        has_chunks = True
                        yield chunk.text
                if has_chunks:
                    return
            except Exception as e:
                logger.warning(f"Gemini streaming exception: {e}")

        # Try local Ollama stream if running
        for base_url in ["http://127.0.0.1:11434", "http://localhost:11434"]:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    tags_res = await client.get(f"{base_url}/api/tags")
                    if tags_res.status_code == 200:
                        models_info = [m.get("name", "") for m in tags_res.json().get("models", [])]
                        model_name = "llama3.2:1b"
                        for m in models_info:
                            if "llama" in m:
                                model_name = m
                                break
                        else:
                            if models_info:
                                model_name = models_info[0]

                        async with client.stream(
                            "POST",
                            f"{base_url}/api/generate",
                            json={"model": model_name, "prompt": full_prompt, "stream": True}
                        ) as resp:
                            if resp.status_code == 200:
                                has_streamed = False
                                async for line in resp.aiter_lines():
                                    if line.strip():
                                        try:
                                            chunk_data = json.loads(line)
                                            token = chunk_data.get("response", "")
                                            if token:
                                                has_streamed = True
                                                yield token
                                            if chunk_data.get("done", False):
                                                break
                                        except Exception:
                                            pass
                                if has_streamed:
                                    return
            except Exception:
                pass

        fallback_text = await self.generate(prompt, context=context)
        yield fallback_text


class OllamaProvider(AIProvider):
    def __init__(self, base_url: str = "http://127.0.0.1:11434", model: str = "llama3.2:1b", embed_model: str = "nomic-embed-text:latest"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.embed_model = embed_model

    async def _get_active_model(self, client: httpx.AsyncClient) -> str:
        urls_to_try = [self.base_url, "http://127.0.0.1:11434"]
        for base in urls_to_try:
            try:
                tags = await client.get(f"{base}/api/tags", timeout=3.0)
                if tags.status_code == 200:
                    models = [m.get("name", "") for m in tags.json().get("models", [])]
                    if self.model in models:
                        return self.model
                    for m in models:
                        if self.model in m or m.startswith(self.model):
                            return m
                    # Look for any llama model
                    for m in models:
                        if "llama" in m.lower():
                            return m
                    if models:
                        return models[0]
            except Exception:
                pass
        return self.model

    async def generate(self, prompt: str, context: Optional[str] = None) -> str:
        full_prompt = f"Context Information:\n{context}\n\nTask:\n{prompt}" if context else prompt
        urls_to_try = [self.base_url, "http://127.0.0.1:11434", "http://localhost:11434"]
        for base in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    active_model = await self._get_active_model(client)
                    res = await client.post(
                        f"{base}/api/generate",
                        json={"model": active_model, "prompt": full_prompt, "stream": False}
                    )
                    if res.status_code == 200:
                        ans = res.json().get("response", "").strip()
                        if ans:
                            return ans
            except Exception:
                pass

        if context:
            clean_bullets = []
            for line in context.split("\n"):
                l = line.strip()
                if l and not l.startswith("--- Source") and not l.startswith("Document:") and not l.startswith("Page:"):
                    if len(l) > 35 and l not in clean_bullets:
                        clean_bullets.append(l)

            bullets_text = "\n- " + "\n- ".join(clean_bullets[:5]) if clean_bullets else "Key sections identified in document."
            return (
                f"### Document Findings\n\n"
                f"Based on the analyzed sections of your document:\n"
                f"{bullets_text}\n\n"
                f"> **Local Ollama Notice:** Could not reach the Ollama server at `{self.base_url}`. Run `ollama serve` or configure your `GEMINI_API_KEY` in `backend/.env`."
            )
        else:
            return (
                f"I am ready to help you analyze your documents and answer questions!\n\n"
                f"> **Setup Note:** Please start your local Ollama server or configure your `GEMINI_API_KEY` in `backend/.env`."
            )

    async def generate_structured(self, prompt: str, schema: Dict[str, Any], context: Optional[str] = None) -> Dict[str, Any]:
        full_prompt = (
            f"Context Information:\n{context}\n\nTask:\n{prompt}\n\n"
            f"Return strictly valid JSON adhering to this schema: {json.dumps(schema)}"
        )
        try:
            raw = await self.generate(full_prompt)
            text = raw.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            text = text.rstrip("`").strip()
            return json.loads(text)
        except Exception:
            props = schema.get("properties", {})
            stub = {}
            for k, meta in props.items():
                t = meta.get("type", "string") if isinstance(meta, dict) else "string"
                t_str = t[0] if isinstance(t, list) else str(t)
                if t_str == "array":
                    stub[k] = []
                elif t_str in ("number", "integer"):
                    stub[k] = None
                elif t_str == "boolean":
                    stub[k] = False
                elif t_str == "object":
                    stub[k] = {}
                else:
                    stub[k] = None
            return stub

    async def embed(self, text: str) -> List[float]:
        urls_to_try = [self.base_url, "http://127.0.0.1:11434"]
        for base in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    res = await client.post(
                        f"{base}/api/embeddings",
                        json={"model": self.embed_model, "prompt": text}
                    )
                    if res.status_code == 200:
                        emb = res.json().get("embedding")
                        if emb:
                            return emb
            except Exception:
                pass

        import hashlib
        import numpy as np
        vec = np.zeros(768, dtype=np.float32)
        words = text.lower().split()
        if not words:
            return vec.tolist()
        for i, word in enumerate(words[:120]):
            h = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)
            pos = h % 768
            sign = 1.0 if ((h >> 8) % 2 == 0) else -1.0
            weight = 1.0 / (1.0 + i * 0.04)
            vec[pos] += sign * weight
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
        b64_img = base64.b64encode(image_bytes).decode("utf-8")
        urls_to_try = [self.base_url, "http://127.0.0.1:11434"]
        for base in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    # Check available models in Ollama to find a vision-capable model if current is text-only
                    tags_res = await client.get(f"{base}/api/tags")
                    vision_model = self.model
                    if tags_res.status_code == 200:
                        available_models = [m.get("name", "") for m in tags_res.json().get("models", [])]
                        for m_name in available_models:
                            if any(v in m_name.lower() for v in ["vision", "llava", "bakllava", "minicpm"]):
                                vision_model = m_name
                                break

                    res = await client.post(
                        f"{base}/api/generate",
                        json={
                            "model": vision_model,
                            "prompt": prompt,
                            "images": [b64_img],
                            "stream": False
                        }
                    )
                    if res.status_code == 200:
                        text = res.json().get("response", "").strip()
                        if text:
                            return text
            except Exception:
                pass

        # Automatic fallback to Gemini if API key is present
        gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not gemini_key:
            from app.core.config import settings
            gemini_key = getattr(settings, "GEMINI_API_KEY", None) or getattr(settings, "GOOGLE_API_KEY", None)

        if gemini_key and gemini_key.strip() and gemini_key.strip() != "dummy_key":
            try:
                gemini_prov = GeminiProvider(api_key=gemini_key)
                return await gemini_prov.generate_from_image(prompt, image_bytes, mime_type)
            except Exception as ge:
                logger.warning(f"Ollama vision offline, Gemini fallback also failed: {ge}")

        raise ValueError(
            "Vision OCR model not ready: Ollama server has no vision model loaded (e.g. 'llama3.2-vision' or 'llava'). "
            "Please run 'ollama pull llama3.2-vision' or set your free 'GEMINI_API_KEY' in backend/.env to use cloud vision OCR."
        )

    async def generate_stream(self, prompt: str, context: Optional[str] = None) -> AsyncIterator[str]:
        full_prompt = f"Context Information:\n{context}\n\nTask:\n{prompt}" if context else prompt
        urls_to_try = [self.base_url, "http://127.0.0.1:11434"]
        for base in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    active_model = await self._get_active_model(client)
                    async with client.stream(
                        "POST",
                        f"{base}/api/generate",
                        json={"model": active_model, "prompt": full_prompt, "stream": True}
                    ) as response:
                        if response.status_code == 200:
                            has_chunks = False
                            async for line in response.aiter_lines():
                                if line.strip():
                                    try:
                                        data = json.loads(line)
                                        chunk = data.get("response", "")
                                        if chunk:
                                            has_chunks = True
                                            yield chunk
                                        if data.get("done", False):
                                            break
                                    except Exception:
                                        pass
                            if has_chunks:
                                return
            except Exception:
                pass

        fallback_text = await self.generate(prompt, context=context)
        yield fallback_text


def get_ai_provider(provider_type: Optional[str] = None, api_key: Optional[str] = None) -> AIProvider:
    from app.core.config import settings
    chosen = (provider_type or settings.AI_PROVIDER).lower()
    if chosen == "ollama":
        return OllamaProvider(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            embed_model=settings.OLLAMA_EMBED_MODEL
        )
    key = (
        api_key
        or settings.GEMINI_API_KEY
        or getattr(settings, "GOOGLE_API_KEY", None)
        or os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or ""
    )
    return GeminiProvider(api_key=key, model=settings.GEMINI_MODEL)
