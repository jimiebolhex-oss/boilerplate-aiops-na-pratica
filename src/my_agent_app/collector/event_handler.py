import asyncio
import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from my_agent_app.models.report import Report, ReportStatus

logger = logging.getLogger(__name__)


class EventHandler:
    def __init__(self, sessionmaker: async_sessionmaker) -> None:
        self._sessionmaker = sessionmaker

    async def _get_active_uids(self, uids: list[str]) -> set[str]:
        async with self._sessionmaker() as session:
            result = await session.execute(
                select(Report.event_uids).where(
                    Report.status.notin_([ReportStatus.CORRIGIDO.value, ReportStatus.INCOMPLETO.value]),
                    Report.event_uids.overlap(uids),
                )
            )
            active: set[str] = set()
            for row in result.scalars():
                active.update(row)
            return active & set(uids)

    async def handle(self, events: list[dict]) -> None:
        uids = [e["uid"] for e in events if e.get("uid")]

        try:
            active_uids = await self._get_active_uids(uids)
        except Exception as e:
            logger.error("Erro ao consultar deduplicação: %s — análise suspensa neste ciclo", e)
            return

        new_events = [e for e in events if e.get("uid") not in active_uids]

        if not new_events:
            logger.info("Todos os %d eventos já estão em tratamento, aguardando próximo ciclo", len(events))
            return

        logger.info(
            "%d eventos novos para análise (%d já em tratamento)",
            len(new_events),
            len(events) - len(new_events),
        )

        report_id = uuid.uuid4()
        new_uids = [e["uid"] for e in new_events if e.get("uid")]

        async with self._sessionmaker() as session:
            report = Report(
                id=report_id,
                markdown="",
                status=ReportStatus.EM_ANALISE.value,
                event_uids=new_uids,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            session.add(report)
            await session.commit()

        logger.info("Relatório %s criado (EM_ANALISE), disparando análise em background", report_id)

        from my_agent_app.agents.root_cause_agent import RootCauseAgent
        agent = RootCauseAgent()
        asyncio.create_task(agent.analyze(new_events, report_id, self._sessionmaker))
