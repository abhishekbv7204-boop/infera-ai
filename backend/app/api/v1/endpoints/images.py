from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import urllib.parse
import uuid
import logging
import os
import httpx

from app.api.deps import get_current_user_optional
from app.models.domain import User

logger = logging.getLogger(__name__)

router = APIRouter()

IMAGES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "uploads", "generated_images"))
os.makedirs(IMAGES_DIR, exist_ok=True)

class ImageGenerateRequest(BaseModel):
    prompt: str
    style: Optional[str] = "technical_diagram" # chalkboard, technical_diagram, photorealistic, 3d_render, minimal_vector
    width: Optional[int] = 1024
    height: Optional[int] = 1024

class ImageGenerateResponse(BaseModel):
    image_url: str
    prompt: str
    enhanced_prompt: str
    style: str
    is_cached: bool = False

STYLE_MODIFIERS = {
    "chalkboard": "academic chalkboard drawing, green slate board texture, realistic chalk strokes in yellow, cyan and white, clean handwriting, labeled schematic, detailed lecture illustration",
    "technical_diagram": "professional technical architecture diagram, crisp vector schematic, clearly labeled blocks and directional flow arrows, high contrast, clean modern UI design, 4k resolution",
    "photorealistic": "photorealistic, cinematic lighting, sharp focus, 8k resolution, professional studio photography, highly detailed",
    "3d_render": "sleek modern 3D isometric render, blender cycles style, vibrant volumetric lighting, futuristic tech aesthetic, clean surfaces",
    "minimal_vector": "flat modern vector art, clean lines, minimalist color palette, modern tech branding aesthetic, SVG style"
}

def detect_style(prompt_text: str, requested_style: Optional[str] = None) -> str:
    p = prompt_text.lower()
    if requested_style and requested_style in STYLE_MODIFIERS:
        return requested_style
    if any(k in p for k in ["chalk", "blackboard", "chalkboard", "lecture", "professor", "class"]):
        return "chalkboard"
    if any(k in p for k in ["3d", "isometric", "render", "volumetric"]):
        return "3d_render"
    if any(k in p for k in ["photo", "photorealistic", "real", "portrait", "cinematic"]):
        return "photorealistic"
    if any(k in p for k in ["vector", "minimal", "flat", "icon", "logo"]):
        return "minimal_vector"
    return "technical_diagram"

@router.get("/file/{filename}")
async def get_image_file(filename: str):
    file_path = os.path.join(IMAGES_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")
    media_type = "image/jpeg"
    if filename.endswith(".svg"):
        media_type = "image/svg+xml"
    elif filename.endswith(".png"):
        media_type = "image/png"
    return FileResponse(file_path, media_type=media_type)

@router.post("/generate", response_model=ImageGenerateResponse)
async def generate_image(
    req: ImageGenerateRequest,
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    if not req.prompt or len(req.prompt.strip()) < 2:
        raise HTTPException(status_code=400, detail="Prompt must not be empty")

    base_prompt = req.prompt.strip()
    style_key = detect_style(base_prompt, req.style)
    modifier = STYLE_MODIFIERS.get(style_key, STYLE_MODIFIERS["technical_diagram"])

    enhanced_prompt = f"{base_prompt}, {modifier}"
    encoded = urllib.parse.quote(enhanced_prompt)
    seed = uuid.uuid4().hex[:8]

    # Use high-speed Pollinations.ai FLUX engine
    remote_url = f"https://image.pollinations.ai/prompt/{encoded}?width={req.width}&height={req.height}&nologo=true&seed={seed}"
    
    unique_filename = f"infera_{style_key}_{seed}.jpg"
    local_path = os.path.join(IMAGES_DIR, unique_filename)
    
    # Try downloading and caching locally so the frontend doesn't suffer timeouts or CORS issues
    is_cached = False
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            res = await client.get(remote_url)
            if res.status_code == 200 and len(res.content) > 1000:
                with open(local_path, "wb") as f:
                    f.write(res.content)
                is_cached = True
    except Exception as e:
        logger.warning(f"Could not download image locally, will fall back to remote or SVG: {e}")

    if is_cached:
        # Serve locally through our API
        final_url = f"http://127.0.0.1:8000/api/v1/images/file/{unique_filename}"
    else:
        # Fallback to direct remote URL
        final_url = remote_url

    return ImageGenerateResponse(
        image_url=final_url,
        prompt=base_prompt,
        enhanced_prompt=enhanced_prompt,
        style=style_key,
        is_cached=is_cached
    )
