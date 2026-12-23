# # ---------------------------------------------------------------------------
# # Endpointy systemowe
# # ---------------------------------------------------------------------------

from fastapi import APIRouter

router = APIRouter(prefix='', tags=['System'])

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "weatherwise-api"}
