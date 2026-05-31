import uuid
from pathlib import Path

import markdown as md_lib
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from my_agent_app.models.report import Report

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter()

BADGE_CLASSES = {
    "EM_ANALISE": "badge-processing",
    "COMPLETO": "badge-complete",
    "INCOMPLETO": "badge-incomplete",
    "CORRIGINDO": "badge-executing",
    "CORRIGIDO": "badge-executed",
    "FALHA_CORRECAO": "badge-execution-failed",
}

MD_EXTENSIONS = ["fenced_code", "tables", "nl2br"]


def _to_html(text: str) -> str:
    return md_lib.markdown(text, extensions=MD_EXTENSIONS)


def _summary(markdown_text: str) -> str:
    for line in markdown_text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line[:120]
    return ""


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})


@router.get("/reports", response_class=HTMLResponse)
async def reports_list(request: Request):
    sessionmaker = request.app.state.sessionmaker
    async with sessionmaker() as session:
        result = await session.execute(select(Report).order_by(Report.created_at.desc()))
        reports = result.scalars().all()

    enriched = [
        {
            "id": r.id,
            "status": r.status,
            "badge_class": BADGE_CLASSES.get(r.status, ""),
            "summary": _summary(r.markdown),
            "created_at": r.created_at,
        }
        for r in reports
    ]

    return templates.TemplateResponse(
        "reports_list.html", {"request": request, "reports": enriched}
    )


@router.get("/reports/{report_id}", response_class=HTMLResponse)
async def report_detail(report_id: str, request: Request):
    try:
        rid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="ID inválido")

    sessionmaker = request.app.state.sessionmaker
    async with sessionmaker() as session:
        report = await session.get(Report, rid)

    if report is None:
        raise HTTPException(status_code=404, detail="Relatório não encontrado")

    return templates.TemplateResponse(
        "report_detail.html",
        {
            "request": request,
            "report": report,
            "html_content": _to_html(report.markdown),
            "fix_html_content": _to_html(report.fix_result) if report.fix_result else None,
            "badge_class": BADGE_CLASSES.get(report.status, ""),
        },
    )
