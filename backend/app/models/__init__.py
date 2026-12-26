"""
Import all ORM models here so that Base.metadata is fully populated
for Alembic autogenerate and for Base.metadata.create_all in tests.
"""
from app.models.user import User  # noqa: F401
from app.models.repository import Repository  # noqa: F401
from app.models.analysis_job import AnalysisJob  # noqa: F401
from app.models.conversation_message import ConversationMessage  # noqa: F401

__all__ = ["User", "Repository", "AnalysisJob", "ConversationMessage"]
