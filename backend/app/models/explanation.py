"""SHAP explainability storage.

`top_features` is a JSON list of per-feature contribution records:

    [{"feature": "packet_rate", "feature_value": 812.5,
      "shap_value": 0.42, "direction": "positive"}, ...]

Values are produced by the real SHAP explainer against the real model —
never fabricated. If SHAP fails, the row records the error instead.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.ml import Prediction


class ShapExplanation(Base):
    """One SHAP explanation for one prediction."""

    __tablename__ = "shap_explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("predictions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    # Explainer used, e.g. "tree_explainer" (TreeSHAP for RF/XGBoost).
    method: Mapped[str] = mapped_column(String(64), nullable=False, default="tree_explainer")
    base_value: Mapped[float | None] = mapped_column(Float)  # expected model output
    output_value: Mapped[float | None] = mapped_column(Float)  # model output for this row
    # Ordered list of feature contributions (highest |shap| first).
    top_features: Mapped[list | None] = mapped_column(JSON)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    # Graceful degradation: when SHAP fails we store why instead of crashing.
    error: Mapped[str | None] = mapped_column(String(1024))

    prediction: Mapped[Prediction] = relationship(back_populates="explanation")

    def __repr__(self) -> str:
        return f"<ShapExplanation pred={self.prediction_id} method={self.method}>"
