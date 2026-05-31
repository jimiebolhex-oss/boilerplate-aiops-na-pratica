import asyncio
import logging
import os
from pathlib import Path

import anthropic
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent

from my_agent_app.agents.mcp_kubernetes import get_kubernetes_tools

logger = logging.getLogger(__name__)

DEFAULT_MAX_ITERATIONS = 25
PROMPT_PATH = Path(__file__).parent / "prompts" / "fix.md"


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


async def execute_fix(report_markdown: str) -> tuple[str, str]:
    prompt_template = PROMPT_PATH.read_text()
    system_prompt = prompt_template.format(report_markdown=report_markdown)
    max_iterations = _get_max_iterations()

    tools = await get_kubernetes_tools()
    llm = ChatAnthropic(model="claude-sonnet-4-6")
    agent = create_react_agent(llm, tools)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="execute a correção"),
    ]

    resultado = ""

    for tentativa in range(3):
        try:
            result = await agent.ainvoke(
                {"messages": messages},
                config={"recursion_limit": max_iterations * 3},
            )

            for msg in reversed(result.get("messages", [])):
                if hasattr(msg, "content") and isinstance(msg.content, str) and msg.content:
                    resultado = msg.content
                    break

            break

        except anthropic.APIError as e:
            if tentativa == 2:
                logger.error("API Claude indisponível após 3 tentativas: %s", e)
                return f"Falha na API Claude: {e}", "FALHA_CORRECAO"
            await asyncio.sleep(2 ** tentativa)

        except GraphRecursionError:
            logger.warning("Agente atingiu limite de iterações (%d)", max_iterations)
            return "Agente atingiu limite de iterações sem concluir a correção.", "FALHA_CORRECAO"

    if not resultado:
        return "Agente retornou resposta vazia.", "FALHA_CORRECAO"

    primeira_linha = resultado.splitlines()[0]

    if primeira_linha.startswith("CORRIGIDO:"):
        status = "CORRIGIDO"
    elif primeira_linha.startswith("FALHA:"):
        status = "FALHA_CORRECAO"
    else:
        logger.warning("Formato inesperado na resposta do agente: %s", primeira_linha)
        status = "FALHA_CORRECAO"

    return resultado, status
