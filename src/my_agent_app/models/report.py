import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from my_agent_app.database import Base


class ReportStatus(str, enum.Enum):
    EM_ANALISE = "EM_ANALISE"
    COMPLETO = "COMPLETO"
    INCOMPLETO = "INCOMPLETO"
    CORRIGINDO = "CORRIGINDO"
    CORRIGIDO = "CORRIGIDO"
    FALHA_CORRECAO = "FALHA_CORRECAO"


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    markdown: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String, nullable=False)
    event_uids: Mapped[list[str]] = mapped_column(ARRAY(Text()), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fix_result: Mapped[str | None] = mapped_column(Text, nullable=True)
