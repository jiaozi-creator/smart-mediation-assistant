import json
from typing import Any

from api import settings
from api.models import CaseReference, EmotionGuidance, LegalReference


class LLMGenerationError(RuntimeError):
    pass


def _build_prompt(
    *,
    description: str,
    dispute_type: str,
    risk_level: str,
    emotion_guidance: EmotionGuidance,
    legal_basis: list[LegalReference],
    case_references: list[CaseReference],
) -> str:
    legal_context = [
        {
            "title": item.title,
            "article": item.article,
            "excerpt": item.excerpt,
            "region": item.region,
            "source_url": item.source_url,
        }
        for item in legal_basis
    ]
    case_context = [
        {
            "title": item.title,
            "summary": item.summary,
            "handling_points": item.handling_points,
            "region": item.region,
            "source_url": item.source_url,
        }
        for item in case_references
    ]
    payload = {
        "case_description": description,
        "dispute_type": dispute_type,
        "risk_level": risk_level,
        "emotion_guidance": emotion_guidance.model_dump(),
        "legal_basis": legal_context,
        "case_references": case_context,
        "task": {
            "goal": "生成用于基层调解的结构化建议",
            "requirements": [
                "只能基于提供的法规和案例生成，不得编造法律依据",
                "输出 JSON，包含 summary, steps, confidence, needs_human_review",
                "steps 为 3-5 条，尽量可执行、口吻中性",
                "若证据不足，confidence 应降低并明确需要人工复核",
            ],
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def generate_with_openai(
    *,
    description: str,
    dispute_type: str,
    risk_level: str,
    emotion_guidance: EmotionGuidance,
    legal_basis: list[LegalReference],
    case_references: list[CaseReference],
) -> dict[str, Any]:
    if not settings.llm_generation_enabled():
        raise LLMGenerationError("OpenAI LLM 未启用或未配置密钥")

    from openai import OpenAI

    client_kwargs: dict[str, Any] = {"api_key": settings.OPENAI_API_KEY}
    if settings.OPENAI_BASE_URL:
        client_kwargs["base_url"] = settings.OPENAI_BASE_URL
    client = OpenAI(**client_kwargs)

    prompt = _build_prompt(
        description=description,
        dispute_type=dispute_type,
        risk_level=risk_level,
        emotion_guidance=emotion_guidance,
        legal_basis=legal_basis,
        case_references=case_references,
    )
    response = client.responses.create(
        model=settings.GENERATION_MODEL,
        instructions=(
            "你是一个严格遵守证据约束的法律调解辅助系统。"
            "只能根据输入中的法律依据和案例摘要生成内容，禁止编造法规。"
            "必须仅输出 JSON，不要输出 markdown。"
        ),
        input=prompt,
    )
    text = response.output_text.strip()
    if not text:
        raise LLMGenerationError("模型未返回有效内容")

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMGenerationError(f"模型返回内容不是合法 JSON: {text[:200]}") from exc

    if not isinstance(data, dict):
        raise LLMGenerationError("模型返回内容格式异常")

    return data
