from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.usage_event import UsageEvent


class UsageRepository:
    """
    Database operations related to usage events.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_idempotency_key(
        self,
        *,
        tenant_id: int,
        idempotency_key: str,
    ) -> UsageEvent | None:
        """
        Find an existing usage event for a tenant and idempotency key.

        This is what allows us to recognize retries.
        """

        statement = select(UsageEvent).where(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.idempotency_key == idempotency_key,
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def create(
        self,
        *,
        tenant_id: int,
        usage_type: str,
        quantity: int,
        idempotency_key: str,
        input_tokens: int = 0,
        cached_input_tokens: int = 0,
        output_tokens: int = 0,
        reasoning_tokens: int = 0,
    ) -> UsageEvent:
        """
        Create and persist one usage event.
        """

        event = UsageEvent(
            tenant_id=tenant_id,
            usage_type=usage_type,
            quantity=quantity,
            idempotency_key=idempotency_key,
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
        )

        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)

        return event

    def get_monthly_usage(
        self,
        *,
        tenant_id: int,
        usage_type: str,
        start: datetime,
        end: datetime,
    ) -> int:
        """
        Return total quantity used during a billing period.
        """

        statement = select(
            func.coalesce(
                func.sum(UsageEvent.quantity),
                0,
            )
        ).where(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.usage_type == usage_type,
            UsageEvent.created_at >= start,
            UsageEvent.created_at < end,
        )

        return int(
            self.db.execute(statement).scalar_one()
        )

    def get_monthly_events(
        self,
        *,
        tenant_id: int,
        start: datetime,
        end: datetime,
    ) -> list[UsageEvent]:
        """
        Return all usage events for the tenant
        during the current billing period.

        We need individual AI events to calculate
        their exact token costs.
        """

        statement = select(UsageEvent).where(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.created_at >= start,
            UsageEvent.created_at < end,
        )

        return list(
            self.db.execute(statement)
            .scalars()
            .all()
        )