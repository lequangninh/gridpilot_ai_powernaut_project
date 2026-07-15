import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sites.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    device_type: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="healthy")
    expected_interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    last_seen_at: Mapped[datetime | None] = mapped_column(nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_error_at: Mapped[datetime | None] = mapped_column(nullable=True)
    has_rejected_readings: Mapped[bool] = mapped_column(default=False)
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    site: Mapped["Site"] = relationship(back_populates="devices")
    telemetry: Mapped[list["Telemetry"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    commands: Mapped[list["Command"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="device", cascade="all, delete-orphan")
