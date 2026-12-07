import asyncio
import logging

logger = logging.getLogger(__name__)


async def notify_idea_created(idea_id, title, author_email):
    await asyncio.sleep(0.5)
    logger.info("Async notification queued for idea #%s (%s) by %s", idea_id, title, author_email)


def run_idea_created_task(idea_id, title, author_email):
    asyncio.run(notify_idea_created(idea_id, title, author_email))
