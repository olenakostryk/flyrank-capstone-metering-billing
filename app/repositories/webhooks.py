from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.webhook_event import ProcessedWebhookEvent


class WebhookRepository:
    """
    Database operations for processed Stripe webhook events.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_event_id(
        self,
        stripe_event_id: str,
    ) -> ProcessedWebhookEvent | None:
        """
        Find a Stripe webhook event that has already been processed.
        """

        statement = select(
            ProcessedWebhookEvent
        ).where(
            ProcessedWebhookEvent.stripe_event_id
            == stripe_event_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def create(
        self,
        *,
        stripe_event_id: str,
        event_type: str,
    ) -> ProcessedWebhookEvent:
        """
        Store a Stripe event as processed.
        """

        event = ProcessedWebhookEvent(
            stripe_event_id=stripe_event_id,
            event_type=event_type,
        )

        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)

        return event