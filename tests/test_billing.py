from app.models import Plan, Subscription, Tenant
from app.repositories.usage import UsageRepository
from app.services.billing import BillingService


def create_free_tenant(db):
    """Create a tenant with an active Free subscription."""

    plan = Plan(
        name="Free",
        api_call_limit=1_000,
        ai_token_limit=100_000,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    tenant = Tenant(name="Billing Test Tenant")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=plan.id,
        status="active",
    )
    db.add(subscription)
    db.commit()

    return tenant


def test_new_ai_usage_is_metered_and_priced(db):
    """
    A new AI request should:
    1. pass quota,
    2. create one usage event,
    3. calculate the expected cost.
    """

    tenant = create_free_tenant(db)

    billing_service = BillingService(db)

    event, created, cost = billing_service.record_usage(
        tenant_id=tenant.id,
        usage_type="AI_TOKENS",
        quantity=1_800,
        idempotency_key="billing-test-1",
        input_tokens=1_000,
        cached_input_tokens=200,
        output_tokens=500,
        reasoning_tokens=100,
    )

    assert created is True
    assert event.tenant_id == tenant.id
    assert event.quantity == 1_800
    assert cost == 1_746_000


def test_retry_returns_same_event_and_same_cost(db):
    """
    A retry with the same idempotency key must not create
    another usage event.
    """

    tenant = create_free_tenant(db)

    billing_service = BillingService(db)

    first_event, first_created, first_cost = (
        billing_service.record_usage(
            tenant_id=tenant.id,
            usage_type="AI_TOKENS",
            quantity=1_800,
            idempotency_key="billing-test-retry",
            input_tokens=1_000,
            cached_input_tokens=200,
            output_tokens=500,
            reasoning_tokens=100,
        )
    )

    second_event, second_created, second_cost = (
        billing_service.record_usage(
            tenant_id=tenant.id,
            usage_type="AI_TOKENS",
            quantity=1_800,
            idempotency_key="billing-test-retry",
            input_tokens=9_999,
            cached_input_tokens=0,
            output_tokens=9_999,
            reasoning_tokens=9_999,
        )
    )

    assert first_created is True
    assert second_created is False

    assert second_event.id == first_event.id
    assert second_cost == first_cost

    # Verify the retry did not create a second row.
    usage_repository = UsageRepository(db)

    event = usage_repository.get_by_idempotency_key(
        tenant_id=tenant.id,
        idempotency_key="billing-test-retry",
    )

    assert event is not None
    assert event.id == first_event.id