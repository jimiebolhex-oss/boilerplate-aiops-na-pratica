import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent
from sqlalchemy.ext.asyncio import async_sessionmaker

from my_agent_app.agents.mcp_kubernetes import get_kubernetes_tools
from my_agent_app.models.report import Report, ReportStatus

logger = logging.getLogger(__name__)

DEFAULT_MAX_ITERATIONS = 25
PROMPT_PATH = Path(__file__).parent / "prompts" / "root_cause_analysis.md"


def _get_max_iterations() -> int:
    raw = os.environ.get("AGENT_MAX_ITERATIONS")
    if raw is None:
        return DEFAULT_MAX_ITERATIONS
    try:
        value = int(raw)
        if value <= 0:
            raise ValueError("must be positive")
        return value
    except (ValueError, TypeError):
        logger.warning(
            "AGENT_MAX_ITERATIONS='%s' inválido, usando padrão %d", raw, DEFAULT_MAX_ITERATIONS
        )
        return DEFAULT_MAX_ITERATIONS


class RootCauseAgent:
    def __init__(self) -> None:
        self._system_prompt = PROMPT_PATH.read_text()
        self._max_iterations = _get_max_iterations()

    async def analyze(
        self, events: list[dict], report_id: uuid.UUID, sessionmaker: async_sessionmaker
    ) -> None:
        markdown = ""
        status = ReportStatus.COMPLETO

        try:
            tools = await get_kubernetes_tools()
            llm = ChatAnthropic(model="claude-sonnet-4-6")
            agent = create_react_agent(llm, tools)

            events_text = json.dumps(events, ensure_ascii=False, indent=2)
            messages = [
                SystemMessage(content=self._system_prompt),
                HumanMessage(content=f"Analise os seguintes eventos Warning do cluster:\n\n{events_text}"),
            ]

            result = await agent.ainvoke(
                {"messages": messages},
                config={"recursion_limit": self._max_iterations * 3},
            )

            for msg in reversed(result.get("messages", [])):
                if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content:
                    markdown = msg.content
                    break

            logger.info("Análise concluída para relatório %s", report_id)

        except GraphRecursionError:
            status = ReportStatus.INCOMPLETO
            logger.warning(
                "Agente atingiu limite de iterações (%d) para relatório %s",
                self._max_iterations,
                report_id,
            )
        except Exception as e:
            status = ReportStatus.INCOMPLETO
            logger.error("Erro na análise do agente para relatório %s: %s", report_id, e)

        async with sessionmaker() as session:
            report = await session.get(Report, report_id)
            if report:
                report.markdown = markdown
                report.status = status.value
                report.updated_at = datetime.now(timezone.utc)
                await session.commit()
                logger.info("Relatório %s atualizado com status %s", report_id, status.value)
