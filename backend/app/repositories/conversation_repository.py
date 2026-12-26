"""Data access for conversation memory."""
from sqlalchemy import delete, select

from app.models.conversation_message import ConversationMessage
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[ConversationMessage]):
    model = ConversationMessage

    async def recent(self, repository_id: str, limit: int) -> list[ConversationMessage]:
        """The latest `limit` messages, oldest first."""
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.repository_id == repository_id)
            .order_by(ConversationMessage.id.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(reversed(result.scalars().all()))

    async def clear(self, repository_id: str) -> None:
        await self.session.execute(
            delete(ConversationMessage).where(ConversationMessage.repository_id == repository_id)
        )
