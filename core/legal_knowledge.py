from api.models import CaseReference, LegalReference
from services.legal_kb_service import search_dual_knowledge


def retrieve_knowledge(
    dispute_type: str,
    description: str,
    preferred_region: str | None = None,
    legal_limit: int = 5,
    case_limit: int = 3,
) -> tuple[list[LegalReference], list[CaseReference]]:
    legal_items, case_items = search_dual_knowledge(
        dispute_type=dispute_type,
        query=description,
        region=preferred_region,
        legal_limit=legal_limit,
        case_limit=case_limit,
    )
    if legal_items or case_items:
        return legal_items, case_items
    return search_dual_knowledge(
        dispute_type=None,
        query=description,
        region=preferred_region,
        legal_limit=legal_limit,
        case_limit=case_limit,
    )
