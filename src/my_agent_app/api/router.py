import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.ext.asyncio import async_sessionmaker

from my_agent_app.models.report import Report, ReportStatus
from my_agent_app.notifications.discord import send_discord_notification

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/api/health")
def health():
    return {"status": "ok"}


@router.post("/api/reports/{report_id}/fix", status_code=202)
async def fix_report(report_id: uuid.UUID, request: Request):
    sessionmaker: async_sessionmaker = request.app.state.sessionmaker

    async with sessionmaker() as session:
        report = await session.get(Report, report_id)

        if report is None:
            raise HTTPException(status_code=404, detail="Relatório não encontrado")

        if report.status != ReportStatus.COMPLETO.value:
            raise HTTPException(
                status_code=409,
                detail=f"Relatório não pode ser corrigido no status atual: {report.status}",
            )

        report_markdown = report.markdown
        report.status = ReportStatus.CORRIGINDO.value
        report.updated_at = datetime.now(timezone.utc)
        await session.commit()

    asyncio.create_task(_run_fix(report_id, report_markdown, sessionmaker))

    return {"status": "accepted", "message": "Correção iniciada"}


async def _run_fix(
    report_id: uuid.UUID, report_markdown: str, sessionmaker: async_sessionmaker
) -> None:
    from my_agent_app.agents.fix_agent import execute_fix

    resultado = ""
    status = ReportStatus.FALHA_CORRECAO.value

    try:
        resultado, status = await execute_fix(report_markdown)
    except Exception as e:
        logger.error("Erro inesperado durante correção do relatório %s: %s", report_id, e)

    async with sessionmaker() as session:
        report = await session.get(Report, report_id)
        if report:
            report.fix_result = resultado
            report.status = status
            report.updated_at = datetime.now(timezone.utc)
            await session.commit()
            logger.info("Relatório %s atualizado com status %s", report_id, status)

    base_url = os.environ.get("APP_BASE_URL", "http://localhost:8000")
    summary = resultado.splitlines()[0] if resultado else "Correção concluída"
    await send_discord_notification(str(report_id), summary, base_url)
