from app.models import Plan, Subscription


class SubscriptionService:
    """
    Business logic for synchronizing Stripe subscription state
    with our local database.
    """

    def __init__(self, db) -> None:
        self.db = db

    def activate_pro(
        self,
        *,
        tenant_id: int,
        stripe_customer_id: str | None,
        stripe_subscription_id: str | None,
        current_period_start=None,
        current_period_end=None,
    ) -> Subscription:
        """
        Change a tenant to the Pro plan.
        """

        tenant_subscription = (
            self.db.query(Subscription)
            .filter(
                Subscription.tenant_id == tenant_id
            )
            .one_or_none()
        )

        if tenant_subscription is None:
            raise ValueError(
                "Tenant does not have a subscription."
            )

        pro_plan = (
            self.db.query(Plan)
            .filter(
                Plan.name == "Pro"
            )
            .one_or_none()
        )

        if pro_plan is None:
            raise ValueError(
                "Pro plan does not exist."
            )

        tenant_subscription.plan_id = pro_plan.id
        tenant_subscription.status = "active"

        tenant_subscription.stripe_customer_id = (
            stripe_customer_id
        )

        tenant_subscription.stripe_subscription_id = (
            stripe_subscription_id
        )

        tenant_subscription.current_period_start = (
            current_period_start
        )

        tenant_subscription.current_period_end = (
            current_period_end
        )

        self.db.commit()
        self.db.refresh(tenant_subscription)

        return tenant_subscription

    def update_from_stripe_subscription(
        self,
        *,
        stripe_subscription,
    ) -> Subscription:
        """
        Synchronize a local subscription from a Stripe
        subscription object.
        """

        stripe_subscription_id = stripe_subscription["id"]

        subscription = (
            self.db.query(Subscription)
            .filter(
                Subscription.stripe_subscription_id
                == stripe_subscription_id
            )
            .one_or_none()
        )

        if subscription is None:
            raise ValueError(
                "Local subscription not found."
            )

        stripe_status = stripe_subscription["status"]

        subscription.status = stripe_status

        period_start = (
            stripe_subscription["current_period_start"]
            if "current_period_start" in stripe_subscription
            else None
        )

        period_end = (
            stripe_subscription["current_period_end"]
            if "current_period_end" in stripe_subscription
            else None
        )

        if period_start is not None:
            from datetime import datetime, timezone

            subscription.current_period_start = (
                datetime.fromtimestamp(
                    period_start,
                    tz=timezone.utc,
                )
            )

        if period_end is not None:
            from datetime import datetime, timezone

            subscription.current_period_end = (
                datetime.fromtimestamp(
                    period_end,
                    tz=timezone.utc,
                )
            )

        self.db.commit()
        self.db.refresh(subscription)

        return subscription

    def cancel_from_stripe(
        self,
        *,
        stripe_subscription,
    ) -> Subscription:
        """
        Mark a local subscription as canceled when Stripe
        reports that the subscription was deleted.
        """

        stripe_subscription_id = stripe_subscription["id"]

        subscription = (
            self.db.query(Subscription)
            .filter(
                Subscription.stripe_subscription_id
                == stripe_subscription_id
            )
            .one_or_none()
        )

        if subscription is None:
            raise ValueError(
                "Local subscription not found."
            )

        subscription.status = "canceled"

        self.db.commit()
        self.db.refresh(subscription)

        return subscription