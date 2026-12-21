import os
import re
import json
import time
import asyncio
import base64
import hashlib
import logging
import httpx
import numpy as np
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, AsyncIterator
import google.generativeai as genai

logger = logging.getLogger(__name__)

_GEMINI_TEXT_COOLDOWN: Dict[str, float] = {}


def _is_gemini_cooling(api_key: str) -> bool:
    if not api_key:
        return True
    return time.monotonic() < _GEMINI_TEXT_COOLDOWN.get(api_key.strip(), 0.0)


def _record_gemini_error(api_key: str, err: Exception) -> bool:
    """Records cooldown if error is quota/rate-limit, timeout, or invalid key. Returns True if retries should abort."""
    msg = str(err).lower()
    if "api_key_invalid" in msg or "api key not valid" in msg:
        _GEMINI_TEXT_COOLDOWN[api_key.strip()] = time.monotonic() + 300.0
        return True
    if "resourceexhausted" in msg or "429" in msg or "quota" in msg or "rate limit" in msg:
        _GEMINI_TEXT_COOLDOWN[api_key.strip()] = time.monotonic() + 120.0
        return True
    if "504" in msg or "deadline" in msg or "timed out" in msg or isinstance(err, asyncio.TimeoutError):
        _GEMINI_TEXT_COOLDOWN[api_key.strip()] = time.monotonic() + 45.0
        return True
    return False


def _unwrap_schema_echo(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """Unwraps small-model responses that echo JSON Schema wrappers like {'type':'object','properties':{...}}."""
    if (
        isinstance(parsed.get("properties"), dict)
        and str(parsed.get("type", "")).lower() == "object"
        and len(parsed) <= 4
    ):
        return parsed["properties"]
    return parsed


def _parse_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Parses a JSON object from raw LLM output, stripping optional markdown fences."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return _unwrap_schema_echo(parsed)
    except json.JSONDecodeError:
        match = re.search(r"(\{[\s\S]*\})", cleaned)
        if match:
            try:
                parsed = json.loads(match.group(1))
                if isinstance(parsed, dict):
                    return _unwrap_schema_echo(parsed)
            except json.JSONDecodeError:
                pass
    return None


def _build_schema_stub(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Builds an empty schema-conformant fallback dict when all AI providers fail."""
    props = schema.get("properties", {})
    result: Dict[str, Any] = {}
    for prop_name, prop_meta in props.items():
        prop_type = prop_meta.get("type", "string") if isinstance(prop_meta, dict) else "string"
        type_val = prop_type[0] if isinstance(prop_type, list) else str(prop_type)
        t_lower = type_val.lower()
        if t_lower == "array":
            result[prop_name] = []
        elif t_lower in ("number", "integer"):
            result[prop_name] = None
        elif t_lower == "boolean":
            result[prop_name] = False
        elif t_lower == "object":
            result[prop_name] = {}
        else:
            result[prop_name] = ""
    return result


def _hash_embedding(text: str, dim: int = 768) -> List[float]:
    """Deterministic local fallback embedding vector when both cloud and Ollama embeddings are offline."""
    vec = np.zeros(dim, dtype=np.float32)
    words = text.lower().split()
    if not words:
        return vec.tolist()
    for i, word in enumerate(words[:120]):
        h = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)
        pos = h % dim
        sign = 1.0 if ((h >> 8) % 2 == 0) else -1.0
        weight = 1.0 / (1.0 + i * 0.04)
        vec[pos] += sign * weight
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


async def _ollama_embed(text: str, base_url: str, embed_model: str) -> Optional[List[float]]:
    """Requests dense semantic embeddings from local Ollama."""
    for base in [base_url.rstrip("/"), "http://127.0.0.1:11434", "http://localhost:11434"]:
        try:
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                res = await client.post(
                    f"{base}/api/embeddings",
                    json={"model": embed_model, "prompt": text}
                )
                if res.status_code == 200:
                    emb = res.json().get("embedding")
                    if emb:
                        return emb
        except Exception:
            pass
    return None


async def _ollama_generate_structured(
    prompt: str,
    schema: Dict[str, Any],
    context: Optional[str] = None,
    base_url: str = "http://127.0.0.1:11434",
    preferred_model: str = "llama3.2:1b",
) -> Optional[Dict[str, Any]]:
    """Generates JSON-mode structured output from local Ollama."""
    full_prompt = (
        f"Context Information:\n{context}\n\nTask:\n{prompt}\n\n"
        f"Return strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
        if context else
        f"Task:\n{prompt}\n\nReturn strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
    )
    for base in [base_url.rstrip("/"), "http://127.0.0.1:11434", "http://localhost:11434"]:
        try:
            async with httpx.AsyncClient(timeout=45.0, trust_env=False) as client:
                tags_res = await client.get(f"{base}/api/tags", timeout=3.0)
                if tags_res.status_code != 200:
                    continue
                models_info = [m.get("name", "") for m in tags_res.json().get("models", [])]
                chosen_model = preferred_model
                if chosen_model not in models_info:
                    llama_match = next((m for m in models_info if "llama" in m.lower()), None)
                    chosen_model = llama_match or (models_info[0] if models_info else preferred_model)
                gen_res = await client.post(
                    f"{base}/api/generate",
                    json={"model": chosen_model, "prompt": full_prompt, "stream": False, "format": "json"}
                )
                if gen_res.status_code == 200:
                    raw_json_str = gen_res.json().get("response", "").strip()
                    parsed = _parse_json_object(raw_json_str)
                    if parsed is not None:
                        return parsed
        except Exception:
            pass
    return None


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
        if api_key is not None:
            self.api_key = api_key
        else:
            self.api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
        self.model_name = model or os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite"
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key":
            try:
                genai.configure(api_key=self.api_key.strip(), transport="rest")
            except Exception:
                pass

    async def generate(self, prompt: str, context: Optional[str] = None) -> str:
        full_prompt = f"Context Information:\n{context}\n\nTask:\n{prompt}" if context else prompt
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and not _is_gemini_cooling(self.api_key):
            models_to_try = list(dict.fromkeys([self.model_name, "gemini-flash-lite-latest", "gemini-3.5-flash-lite"]))
            for m_candidate in models_to_try:
                try:
                    model = genai.GenerativeModel(m_candidate)
                    response = await asyncio.wait_for(
                        asyncio.to_thread(model.generate_content, full_prompt, request_options={"timeout": 15.0}),
                        timeout=17.0,
                    )
                    if response and response.text:
                        return response.text.strip()
                except Exception as e:
                    logger.warning(f"Gemini generate API error on {m_candidate}: {e or repr(e)}")
                    if _record_gemini_error(self.api_key, e):
                        break

        # 1. Fallback to local Ollama if running
        for base_url in ["http://127.0.0.1:11434", "http://localhost:11434"]:
            try:
                async with httpx.AsyncClient(timeout=45.0, trust_env=False) as client:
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
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and not _is_gemini_cooling(self.api_key):
            full_prompt = (
                f"Context Information:\n{context}\n\nTask:\n{prompt}\n\n"
                f"Return strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
                if context else
                f"Task:\n{prompt}\n\nReturn strictly valid JSON conforming to this schema:\n{json.dumps(schema)}"
            )
            models_to_try = list(dict.fromkeys([self.model_name, "gemini-flash-lite-latest", "gemini-3.5-flash-lite"]))
            for m_candidate in models_to_try:
                try:
                    model = genai.GenerativeModel(
                        m_candidate,
                        generation_config={"response_mime_type": "application/json"}
                    )
                    response = await asyncio.wait_for(
                        asyncio.to_thread(model.generate_content, full_prompt, request_options={"timeout": 18.0}),
                        timeout=20.0,
                    )
                    if response and response.text:
                        parsed = _parse_json_object(response.text)
                        if parsed is not None:
                            return parsed
                except Exception as e:
                    logger.warning(f"Gemini generate_structured fallback on {m_candidate}: {e or repr(e)}")
                    if _record_gemini_error(self.api_key, e):
                        break

        # Fallback to local Ollama if available
        ollama_base = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        ollama_model = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")
        parsed_ollama = await _ollama_generate_structured(
            prompt=prompt, schema=schema, context=context, base_url=ollama_base, preferred_model=ollama_model
        )
        if parsed_ollama is not None:
            return parsed_ollama

        return _build_schema_stub(schema)

    async def embed(self, text: str) -> List[float]:
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and not _is_gemini_cooling(self.api_key):
            try:
                result = await asyncio.to_thread(
                    genai.embed_content,
                    model="models/text-embedding-004",
                    content=text,
                    task_type="retrieval_document"
                )
                if result and "embedding" in result:
                    return result["embedding"]
            except Exception as e:
                _record_gemini_error(self.api_key, e)

        # Fallback to local Ollama semantic embeddings (nomic-embed-text) before hashing
        ollama_base = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        ollama_embed_model = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text:latest")
        emb = await _ollama_embed(text, ollama_base, ollama_embed_model)
        if emb:
            return emb

        return _hash_embedding(text)

    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
        if not (self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key"):
            raise ValueError("OCR extraction requires a valid Google Gemini API key.")
        if _is_gemini_cooling(self.api_key):
            raise ValueError("Gemini API quota cooldown active; falling back to local OCR.")

        try:
            genai.configure(api_key=self.api_key.strip(), transport="rest")
            models_to_try = list(dict.fromkeys([self.model_name, "gemini-flash-lite-latest", "gemini-3.5-flash-lite"]))
            image_part = {"mime_type": mime_type, "data": image_bytes}
            last_err = None
            for m_candidate in models_to_try:
                try:
                    model = genai.GenerativeModel(m_candidate)
                    response = await asyncio.wait_for(
                        asyncio.to_thread(model.generate_content, [prompt, image_part], request_options={"timeout": 15.0}),
                        timeout=17.0,
                    )
                    text = ""
                    try:
                        if response and response.text:
                            text = response.text.strip()
                    except Exception:
                        text = ""

                    if text:
                        return text
                except Exception as me:
                    last_err = me
                    if _record_gemini_error(self.api_key, me):
                        break
                    continue

            if last_err:
                raise last_err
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
        if self.api_key and self.api_key.strip() and self.api_key.strip() != "dummy_key" and not _is_gemini_cooling(self.api_key):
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
                _record_gemini_error(self.api_key, e)

        # Try local Ollama stream if running
        for base_url in ["http://127.0.0.1:11434", "http://localhost:11434"]:
            try:
                async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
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
                async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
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
        parsed = await _ollama_generate_structured(
            prompt=prompt, schema=schema, context=context, base_url=self.base_url, preferred_model=self.model
        )
        if parsed is not None:
            return parsed
        return _build_schema_stub(schema)

    async def embed(self, text: str) -> List[float]:
        emb = await _ollama_embed(text, self.base_url, self.embed_model)
        if emb:
            return emb
        return _hash_embedding(text)

    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
        b64_img = base64.b64encode(image_bytes).decode("utf-8")
        urls_to_try = [self.base_url, "http://127.0.0.1:11434"]
        for base in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
                    tags_res = await client.get(f"{base}/api/tags", timeout=2.0)
                    vision_model = None
                    if tags_res.status_code == 200:
                        available_models = [m.get("name", "") for m in tags_res.json().get("models", [])]
                        for m_name in available_models:
                            if any(v in m_name.lower() for v in ["vision", "llava", "bakllava", "minicpm"]):
                                vision_model = m_name
                                break

                    if vision_model:
                        res = await client.post(
                            f"{base}/api/generate",
                            json={
                                "model": vision_model,
                                "prompt": prompt,
                                "images": [b64_img],
                                "stream": False
                            },
                            timeout=45.0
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
                async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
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
