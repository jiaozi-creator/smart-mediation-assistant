from fastapi import APIRouter, HTTPException, Query

from api.models import (
    HealthProfileResponse,
    HealthResponse,
    IngestBuildRequest,
    IngestBuildResponse,
    KnowledgeSearchResponse,
    MediationRequest,
    MediationResponse,
    MockCasesResponse,
    RuntimeProfileResponse,
)
from data.mock_data_generator import get_mock_cases, get_mock_mediation
from repositories.knowledge_repository import knowledge_counts
from services.ingest_service import build_real_knowledge_base
from services.legal_kb_service import get_runtime_profile, has_knowledge_bases, search_dual_knowledge
from services.mediation_service import generate_mediation

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check() -> HealthResponse:
    runtime = get_runtime_profile()
    return HealthResponse(
        status="ok",
        knowledge_base_loaded=has_knowledge_bases(),
        retrieval_mode=runtime.retrieval_mode,
        database_connected=runtime.database_connected,
    )


@router.get("/system/runtime-profile", response_model=RuntimeProfileResponse, tags=["system"])
async def runtime_profile() -> RuntimeProfileResponse:
    return RuntimeProfileResponse(runtime=get_runtime_profile(), counts=knowledge_counts())


@router.get("/system/health-profile", response_model=HealthProfileResponse, tags=["system"])
async def health_profile() -> HealthProfileResponse:
    return HealthProfileResponse(runtime=get_runtime_profile())


@router.post("/system/build-real-kb", response_model=IngestBuildResponse, tags=["system"])
async def build_real_kb(payload: IngestBuildRequest) -> IngestBuildResponse:
    return build_real_knowledge_base(
        laws_path=payload.laws_path,
        cases_path=payload.cases_path,
        rebuild=payload.rebuild,
    )


@router.get("/mock/cases", response_model=MockCasesResponse, tags=["mock"])
async def read_mock_cases() -> MockCasesResponse:
    return MockCasesResponse(cases=get_mock_cases())


@router.get("/mock/mediation/{case_id}", response_model=MediationResponse, tags=["mock"])
async def read_mock_mediation(case_id: str) -> MediationResponse:
    result = get_mock_mediation(case_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"未找到案例 {case_id} 对应的模拟调解方案")
    return result


@router.post("/mediate", response_model=MediationResponse, tags=["mediation"])
async def create_mediation(payload: MediationRequest) -> MediationResponse:
    return generate_mediation(payload)


@router.get("/knowledge/search", response_model=KnowledgeSearchResponse, tags=["knowledge"])
async def knowledge_search(
    q: str = Query(default="", description="关键词，例如 噪音 物业 施工"),
    dispute_type: str | None = Query(default=None, description="纠纷类型，例如 邻里纠纷"),
    region: str | None = Query(default=None, description="区域，例如 北京"),
    legal_limit: int = Query(default=5, ge=1, le=20),
    case_limit: int = Query(default=3, ge=1, le=10),
) -> KnowledgeSearchResponse:
    legal_items, case_items = search_dual_knowledge(
        dispute_type=dispute_type,
        query=q,
        region=region,
        legal_limit=legal_limit,
        case_limit=case_limit,
    )
    return KnowledgeSearchResponse(
        legal_items=legal_items,
        case_items=case_items,
        total_legal=len(legal_items),
        total_cases=len(case_items),
        runtime=get_runtime_profile(),
    )
