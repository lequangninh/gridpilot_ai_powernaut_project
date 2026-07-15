import uuid
from datetime import datetime

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class OptimizationPlan(Base):
    __tablename__ = "optimization_plans"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sites.id", ondelete="CASCADE"), nullable=False
    )
    start_time: Mapped[datetime] = mapped_column(nullable=False)
    end_time: Mapped[datetime] = mapped_column(nullable=False)
    baseline_cost_eur: Mapped[float] = mapped_column(Float, nullable=False)
    optimized_cost_eur: Mapped[float] = mapped_column(Float, nullable=False)
    projected_savings_eur: Mapped[float] = mapped_column(Float, nullable=False)
    grid_peak_reduction_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    self_consumption_increase_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    schedule: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")

    site: Mapped["Site"] = relationship(back_populates="optimization_plans")
