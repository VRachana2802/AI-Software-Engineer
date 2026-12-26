"""The one place that talks to the chat model, so tests can swap it out."""
from app.core.config import settings


class LLMNotConfiguredError(Exception):
    pass


async def complete(system: str, user: str) -> str:
    if not settings.OPENAI_API_KEY:
        raise LLMNotConfiguredError("Set OPENAI_API_KEY to use the assistant")

    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(model=settings.OPENAI_MODEL, api_key=settings.OPENAI_API_KEY, temperature=0.2)
    response = await llm.ainvoke([("system", system), ("human", user)])
    return response.content
