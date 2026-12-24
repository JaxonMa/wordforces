# AI 辅助生成，见根目录 README.md
"""本地大模型（OpenAI 兼容接口）与 Stable Diffusion WebUI 调用。任何失败都降级为 503。"""

import base64
import binascii
import json
import logging
import re
import uuid
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ..config import STATIC_DIR, settings
from ..errors import AppError

logger = logging.getLogger(__name__)
Model = TypeVar("Model", bound=BaseModel)

SYSTEM_PROMPT = (
    "你是英语词汇学习工具的后端。只输出一个 JSON 对象，不要输出解释、寒暄、鼓励语、口号或自我介绍。"
    "中文内容简练、具体。"
)
IMAGE_DIR = STATIC_DIR / "generated"
IMAGE_MODEL_NAME = "stable-diffusion-webui"


def require_enabled() -> None:
    if not settings.ai_enabled:
        raise AppError("AI_SERVICE_UNAVAILABLE", "AI 服务未启用")


def _post(url: str, payload: dict, timeout: float, headers: dict | None = None) -> dict:
    try:
        response = httpx.post(url, json=payload, timeout=timeout, headers=headers, trust_env=False)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("AI request failed: %s", error)
        raise AppError("AI_SERVICE_UNAVAILABLE", "AI 服务不可用")


def chat_json(instruction: str, schema: type[Model]) -> Model:
    require_enabled()
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else None
    data = _post(
        f"{settings.llm_base_url.rstrip('/')}/chat/completions",
        {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": instruction},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.7,
            "stream": False,
        },
        settings.llm_timeout,
        headers,
    )
    try:
        content = data["choices"][0]["message"]["content"]
        # 兼容推理模型的思考段落和代码块包裹
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return schema.model_validate(json.loads(content[content.index("{") : content.rindex("}") + 1]))
    except (KeyError, IndexError, TypeError, ValueError, ValidationError) as error:
        logger.warning("invalid AI response: %s", error)
        raise AppError("AI_SERVICE_UNAVAILABLE", "AI 返回格式错误，请重试")


def generate_image(prompt: str) -> str:
    """生成图片并返回站内 URL。"""
    require_enabled()
    data = _post(
        f"{settings.image_base_url.rstrip('/')}/sdapi/v1/txt2img",
        {
            "prompt": prompt,
            "negative_prompt": "text, letters, watermark, lowres",
            "steps": 20,
            "width": 512,
            "height": 512,
        },
        settings.image_timeout,
    )
    try:
        image = base64.b64decode(data["images"][0], validate=True)
    except (KeyError, IndexError, TypeError, binascii.Error):
        raise AppError("AI_SERVICE_UNAVAILABLE", "生图服务返回格式错误")
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.png"
    (IMAGE_DIR / name).write_bytes(image)
    return f"/static/generated/{name}"
