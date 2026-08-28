from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    api_call_limit: Mapped[int] = mapped_column(
        nullable=False,
    )

    ai_token_limit: Mapped[int] = mapped_column(
        nullable=False,
    )

    # One plan can be used by many subscriptions.
    subscriptions = relationship(
        "Subscription",
        back_populates="plan",
    )