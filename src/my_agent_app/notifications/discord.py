import asyncio
import logging
import os

import httpx

logger = logging.getLogger(__name__)

DISCORD_API = "https://discord.com/api/v10"


async def send_discord_notification(report_id: str, summary: str, base_url: str) -> None:
    token = os.environ.get("DISCORD_BOT_TOKEN")
    channel_id = os.environ.get("DISCORD_CHANNEL_ID")

    if not token or not channel_id:
        logger.debug("Discord não configurado, notificação ignorada")
        return

    link = f"{base_url}/reports/{report_id}"
    content = f"**Relatório {str(report_id)[:8]}**\n{summary}\n{link}"
    url = f"{DISCORD_API}/channels/{channel_id}/messages"

    for tentativa in range(3):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json={"content": content},
                    headers={"Authorization": f"Bot {token}"},
                    timeout=10,
                )
                response.raise_for_status()
                return
        except httpx.HTTPError as e:
            if tentativa == 2:
                logger.error("Falha ao enviar notificação Discord após 3 tentativas: %s", e)
                return
            await asyncio.sleep(2 ** tentativa)
