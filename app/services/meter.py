from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.usage_event import UsageEvent
from app.repositories.usage import UsageRepository


class MeterService:
    """Business logic for recording billable usage."""

    def __init__(
        self,
        db: Session,
        usage_repository: UsageRepository,
    ) -> None:
        self.db = db
        self.usage_repository = usage_repository

    def record(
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
    ) -> tuple[UsageEvent, bool]:
        """
        Record one usage event.

        Returns:
            (usage_event, True)  -> newly created
            (usage_event, False) -> existing idempotent request
        """

        # Check whether this request was already processed.
        existing = self.usage_repository.get_by_idempotency_key(
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
        )

        if existing is not None:
            return existing, False

        event = UsageEvent(
            tenant_id=tenant_id,
            usage_type=usage_type,
            quantity=quantity,
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
            idempotency_key=idempotency_key,
        )

        self.db.add(event)

        try:
            self.db.commit()
        except IntegrityError:
            # Another request may have inserted the same
            # tenant/idempotency key before this transaction committed.
            self.db.rollback()

            existing = self.usage_repository.get_by_idempotency_key(
                tenant_id=tenant_id,
                idempotency_key=idempotency_key,
            )

            if existing is not None:
                return existing, False

            raise

        self.db.refresh(event)

        return event, True