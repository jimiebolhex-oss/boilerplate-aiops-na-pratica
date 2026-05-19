from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse("<h1>AIOps Agent</h1><p>PRD 001 — coleta de eventos em andamento.</p>")
