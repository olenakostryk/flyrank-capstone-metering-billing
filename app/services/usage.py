from app.models.plan import Plan
from app.services.billing_period import current_month_period
from app.services.cost import CostService
from app.repositories.usage import UsageRepository
from app.repositories.subscriptions import SubscriptionRepository


class UsageService:
    """
    Builds the monthly usage summary for a tenant.
    """

    def __init__(self, db) -> None:
        self.usage_repository = UsageRepository(db)
        self.subscription_repository = SubscriptionRepository(db)

    def get_summary(self, tenant_id: int) -> dict:
        """
        Return current monthly usage, limits, and total cost.
        """

        subscription = (
            self.subscription_repository.get_for_tenant(
                tenant_id
            )
        )

        if subscription is None:
            raise ValueError(
                "Tenant does not have a subscription."
            )

        plan = subscription.plan

        start, end = current_month_period()

        api_calls_used = (
            self.usage_repository.get_monthly_usage(
                tenant_id=tenant_id,
                usage_type="API_CALL",
                start=start,
                end=end,
            )
        )

        ai_tokens_used = (
            self.usage_repository.get_monthly_usage(
                tenant_id=tenant_id,
                usage_type="AI_TOKENS",
                start=start,
                end=end,
            )
        )

        events = self.usage_repository.get_monthly_events(
            tenant_id=tenant_id,
            start=start,
            end=end,
        )

        total_cost = 0

        for event in events:
            if event.usage_type == "AI_TOKENS":
                total_cost += CostService.calculate_ai_token_cost(
                    input_tokens=event.input_tokens,
                    cached_input_tokens=event.cached_input_tokens,
                    output_tokens=event.output_tokens,
                    reasoning_tokens=event.reasoning_tokens,
                )

        return {
            "period": start.strftime("%Y-%m"),
            "api_calls_used": api_calls_used,
            "api_calls_limit": plan.api_call_limit,
            "ai_tokens_used": ai_tokens_used,
            "ai_tokens_limit": plan.ai_token_limit,
            "cost_nano_usd": total_cost,
        }