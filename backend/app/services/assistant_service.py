"""Memory plus the assistant graph: load recent turns, run, save the new turn."""
from app.agents.assistant.graph import assistant_graph
from app.models.conversation_message import ConversationMessage
from app.models.repository import Repository
from app.repositories.conversation_repository import ConversationRepository

MEMORY_MESSAGES = 6
_MEMORY_CHARS = 2000


class AssistantService:
    def __init__(self, conversations: ConversationRepository):
        self.conversations = conversations

    async def chat(
        self, repository: Repository, message: str, task: str | None, diff: str | None
    ) -> dict:
        history = [
            {"role": m.role, "content": m.content[:_MEMORY_CHARS]}
            for m in await self.conversations.recent(repository.id, MEMORY_MESSAGES)
        ]
        state = await assistant_graph.ainvoke(
            {
                "repository_id": repository.id,
                "message": message,
                "task": task,
                "diff": diff,
                "history": history,
            }
        )

        # Saved only after success, so a failed call leaves no half turn behind.
        for role, content in (("user", message), ("assistant", state["answer"])):
            await self.conversations.add(
                ConversationMessage(
                    repository_id=repository.id, role=role, task=state["task"], content=content
                )
            )
        await self.conversations.commit()
        return state
