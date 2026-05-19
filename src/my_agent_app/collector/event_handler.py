import logging

from sqlalchemy.ext.asyncio import async_sessionmaker

logger = logging.getLogger(__name__)


class EventHandler:
    def __init__(self, sessionmaker: async_sessionmaker) -> None:
        self._sessionmaker = sessionmaker

    async def handle(self, events: list[dict]) -> None:
        logger.info("EventHandler recebeu %d eventos (placeholder PRD 001):", len(events))
        for event in events:
            logger.info(
                "[%s] %s/%s — %s: %s",
                event.get("timestamp"),
                event.get("namespace"),
                event.get("involved_object", {}).get("name"),
                event.get("reason"),
                event.get("message"),
            )
