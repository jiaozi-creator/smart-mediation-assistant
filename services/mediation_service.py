from uuid import uuid4

from api.models import MediationRequest, MediationResponse
from core.decision_support import build_steps, build_summary
from core.dispute_recognition import recognize_dispute
from core.emotion_guidance import build_emotion_guidance
from core.legal_knowledge import retrieve_knowledge
from services.legal_kb_service import get_runtime_profile
from services.llm_generation_service import LLMGenerationError, generate_with_openai


def _dedupe_by_id(items):
    seen: set[str] = set()
    result = []
    for item in items:
        item_id = getattr(item, "id", None)
        if item_id and item_id not in seen:
            seen.add(item_id)
            result.append(item)
    return result


def _retrieve_with_fallbacks(payload: MediationRequest, dispute_type: str):
    # 第一次：按识别出的纠纷类型 + 地区检索
    legal_basis, case_references = retrieve_knowledge(
        dispute_type,
        payload.description,
        payload.preferred_region,
    )

    # 第二次：如果法条没命中，去掉地区限制再检索一次
    if not legal_basis:
        more_legal, more_cases = retrieve_knowledge(
            dispute_type,
            payload.description,
            None,
        )
        legal_basis = _dedupe_by_id([*legal_basis, *more_legal])
        case_references = _dedupe_by_id([*case_references, *more_cases])

    # 第三次：如果仍然没有法条，再去掉纠纷类型限制，做宽松检索
    if not legal_basis:
        more_legal, more_cases = retrieve_knowledge(
            None,
            payload.description,
            None,
        )
        legal_basis = _dedupe_by_id([*legal_basis, *more_legal])
        case_references = _dedupe_by_id([*case_references, *more_cases])

    # 第四次：如果案例也没命中，至少再做一次“无类型 + 原地区”检索
    if not case_references:
        _, more_cases = retrieve_knowledge(
            None,
            payload.description,
            payload.preferred_region,
        )
        case_references = _dedupe_by_id([*case_references, *more_cases])

    return legal_basis, case_references


def generate_mediation(payload: MediationRequest) -> MediationResponse:
    recognition = recognize_dispute(payload.description)

    legal_basis, case_references = _retrieve_with_fallbacks(
        payload=payload,
        dispute_type=recognition.dispute_type,
    )

    emotion_guidance = build_emotion_guidance(payload.description)
    runtime = get_runtime_profile()

    summary = build_summary(
        recognition.dispute_type,
        recognition.matched_keywords,
        legal_basis,
        case_references,
    )
    steps = build_steps(recognition.dispute_type, legal_basis, case_references)
    confidence = recognition.confidence
    needs_human_review = True

    # 关键修复：
    # 以前只有 legal_basis 非空才会进 LLM，导致“有案例、无法条”时完全不走生成。
    # 现在改成：只要法条或案例命中任意一种，就允许走 LLM。
    if runtime.supports_rag_generation and (legal_basis or case_references):
        try:
            llm_output = generate_with_openai(
                description=payload.description,
                dispute_type=recognition.dispute_type,
                risk_level=recognition.risk_level,
                emotion_guidance=emotion_guidance,
                legal_basis=legal_basis,
                case_references=case_references,
            )
            if isinstance(llm_output.get("summary"), str) and llm_output["summary"].strip():
                summary = llm_output["summary"].strip()
            if isinstance(llm_output.get("steps"), list):
                llm_steps = [str(item).strip() for item in llm_output["steps"] if str(item).strip()]
                if llm_steps:
                    steps = llm_steps[:5]
            if isinstance(llm_output.get("confidence"), (int, float)):
                confidence = round(float(llm_output["confidence"]), 2)
            if isinstance(llm_output.get("needs_human_review"), bool):
                needs_human_review = llm_output["needs_human_review"]
        except LLMGenerationError:
            runtime.notes.append("LLM 生成失败，已自动回退到规则拼装结果。")

    return MediationResponse(
        case_id=str(uuid4()),
        dispute_type=recognition.dispute_type,
        legal_basis=legal_basis,
        case_references=case_references,
        steps=steps,
        needs_human_review=needs_human_review,
        source="live",
        summary=summary,
        matched_keywords=recognition.matched_keywords,
        risk_level=recognition.risk_level,
        confidence=confidence,
        emotion_guidance=emotion_guidance,
        runtime=runtime,
    )