from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

#this store how many calls and tokens user can use
class Plan(Base):
    __tablename__ = "plans"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )
    api_call_limit: Mapped[int] = mapped_column(nullable=False)
    ai_token_limits: Mapped[int] = mapped_column(nullable=False)
    