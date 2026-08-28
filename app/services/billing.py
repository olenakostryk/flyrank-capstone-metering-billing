from sqlalchemy.orm import Session

from app.repositories.subscriptions import SubscriptionRepository
from app.repositories.usage import UsageRepository
from app.services.cost import CostService
from app.services.meter import MeterService
from app.services.quota import QuotaExceededError, QuotaService


class BillingService:
    """
    Coordinates the business workflow for one billable request.

    This class does not know anything about HTTP status codes.
    It only deals with business rules.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

        # Repository objects handle database access.
        self.usage_repository = UsageRepository(db)
        self.subscription_repository = SubscriptionRepository(db)

        # Services handle the business rules.
        self.meter_service = MeterService(
            db=db,
            usage_repository=self.usage_repository,
        )

        self.quota_service = QuotaService(
            usage_repository=self.usage_repository,
            subscription_repository=self.subscription_repository,
        )

    def record_usage(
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
    ):
        """
        Record one billable action.

        Returns:
            usage event,
            whether it was newly created,
            calculated cost in nano-USD.
        """

        # ---------------------------------------------------------
        # 1. Check idempotency FIRST.
        #
        # A retry is not a new billable action, so we return the
        # original event without running quota checks again.
        # ---------------------------------------------------------
        existing = self.usage_repository.get_by_idempotency_key(
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
        )

        if existing is not None:
            cost = self._calculate_cost(existing)

            return existing, False, cost

        # ---------------------------------------------------------
        # 2. Validate the usage type.
        # ---------------------------------------------------------
        if usage_type == "API_CALL":
            self.quota_service.check_api_call_quota(
                tenant_id=tenant_id,
                requested=quantity,
            )

        elif usage_type == "AI_TOKENS":
            self.quota_service.check_ai_token_quota(
                tenant_id=tenant_id,
                requested=quantity,
            )

        else:
            raise ValueError(
                f"Unsupported usage type: {usage_type}"
            )

        # ---------------------------------------------------------
        # 3. Record the usage only after the quota check succeeds.
        # ---------------------------------------------------------
        event, created = self.meter_service.record(
            tenant_id=tenant_id,
            usage_type=usage_type,
            quantity=quantity,
            idempotency_key=idempotency_key,
            input_tokens=input_tokens,
            cached_input_tokens=cached_input_tokens,
            output_tokens=output_tokens,
            reasoning_tokens=reasoning_tokens,
        )

        # ---------------------------------------------------------
        # 4. Calculate cost.
        # ---------------------------------------------------------
        cost = self._calculate_cost(event)

        return event, created, cost

    @staticmethod
    def _calculate_cost(event) -> int:
        """
        Calculate the cost of an existing usage event.

        API-call pricing is not yet defined, so API calls currently
        produce zero cost.

        AI tokens use the pinned token pricing rules.
        """

        if event.usage_type == "AI_TOKENS":
            return CostService.calculate_ai_token_cost(
                input_tokens=event.input_tokens,
                cached_input_tokens=event.cached_input_tokens,
                output_tokens=event.output_tokens,
                reasoning_tokens=event.reasoning_tokens,
            )

        return 0