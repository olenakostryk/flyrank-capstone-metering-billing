from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.subscription import Subscription


class SubscriptionRepository:
    """Database operations related to subscriptions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_tenant(
        self,
        tenant_id: int,
    ) -> Subscription | None:
        """Return the current subscription for a tenant."""

        statement = select(Subscription).where(
            Subscription.tenant_id == tenant_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def get_by_stripe_subscription_id(
        self,
        stripe_subscription_id: str,
    ) -> Subscription | None:
        """
        Find a local subscription using the Stripe subscription ID.
        """

        statement = select(Subscription).where(
            Subscription.stripe_subscription_id
            == stripe_subscription_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def get_by_stripe_customer_id(
        self,
        stripe_customer_id: str,
    ) -> Subscription | None:
        """
        Find a local subscription using the Stripe customer ID.
        """

        statement = select(Subscription).where(
            Subscription.stripe_customer_id
            == stripe_customer_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()