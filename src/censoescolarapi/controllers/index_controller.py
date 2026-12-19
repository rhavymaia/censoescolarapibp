from fastapi import APIRouter

router = APIRouter(tags=["index"])


@router.get("/")
def index():
    return {"versao": "0.0.1"}


@router.get("/health")
def health():
    return {"health": "ok"}
