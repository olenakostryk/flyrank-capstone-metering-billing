from datetime import datetime, timezone

from app.models.plan import Plan
from app.models.subscription import Subscription
from app.repositories.subscriptions import SubscriptionRepository
from app.repositories.usage import UsageRepository
from app.services.billing_period import current_month_period



class QuotaExceededError(Exception):
    """Raised when a usage request would exceed the tenant's quota."""

    def __init__(self, message: str, used: int, limit: int) -> None:
        super().__init__(message)

        self.message = message
        self.used = used
        self.limit = limit


class QuotaService:
    """Business logic for checking monthly usage limits."""

    def __init__(
        self,
        usage_repository: UsageRepository,
        subscription_repository: SubscriptionRepository,
    ) -> None:
        self.usage_repository = usage_repository
        self.subscription_repository = subscription_repository

    def get_subscription(self, tenant_id: int) -> Subscription:
        subscription = self.subscription_repository.get_for_tenant(tenant_id)

        if subscription is None:
            raise ValueError("Tenant does not have a subscription.")

        return subscription

    def get_plan(self, tenant_id: int) -> Plan:
        subscription = self.get_subscription(tenant_id)

        return subscription.plan

    def check_api_call_quota(
        self,
        *,
        tenant_id: int,
        requested: int,
    ) -> None:
        """Raise QuotaExceededError if the API quota would be exceeded."""

        plan = self.get_plan(tenant_id)

        start, end = current_month_period()

        used = self.usage_repository.get_monthly_usage(
            tenant_id=tenant_id,
            usage_type="API_CALL",
            start=start,
            end=end,
        )

        if used + requested > plan.api_call_limit:
            raise QuotaExceededError(
                message="Monthly API call quota exceeded.",
                used=used,
                limit=plan.api_call_limit,
            )

    def check_ai_token_quota(
        self,
        *,
        tenant_id: int,
        requested: int,
    ) -> None:
        """
        Raise QuotaExceededError if the AI-token quota would be exceeded.
        """

        # Get the tenant's current subscription and plan.
        plan = self.get_plan(tenant_id)

        # Determine the current monthly billing period.
        start, end = current_month_period()

        # Calculate how many AI tokens the tenant has already used.
        used = self.usage_repository.get_monthly_usage(
            tenant_id=tenant_id,
            usage_type="AI_TOKENS",
            start=start,
            end=end,
        )

        # Reaching the limit is allowed.
        # Exceeding the limit is rejected.
        if used + requested > plan.ai_token_limit:
            raise QuotaExceededError(
                message="Monthly AI token quota exceeded.",
                used=used,
                limit=plan.ai_token_limit,
            )