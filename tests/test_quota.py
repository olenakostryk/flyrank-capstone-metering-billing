import pytest

from app.models import Plan, Subscription, Tenant
from app.repositories.subscriptions import SubscriptionRepository
from app.repositories.usage import UsageRepository
from app.services.billing_period import current_month_period
from app.services.quota import QuotaExceededError, QuotaService


def create_free_tenant(db):
    """
    Create a tenant whose subscription uses the Free plan.
    """

    # Create the Free plan.
    plan = Plan(
        name="Free",
        api_call_limit=1_000,
        ai_token_limit=100_000,
    )

    db.add(plan)
    db.commit()
    db.refresh(plan)

    # Create the tenant.
    tenant = Tenant(name="Quota Test Tenant")

    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    # Give the tenant an active Free subscription.
    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=plan.id,
        status="active",
    )

    db.add(subscription)
    db.commit()

    return tenant


def add_api_usage(db, tenant_id: int, amount: int):
    """
    Insert existing API usage for the current billing month.
    """

    usage_repository = UsageRepository(db)

    for i in range(amount):
        usage_repository.create(
            tenant_id=tenant_id,
            usage_type="API_CALL",
            quantity=1,
            idempotency_key=f"seed-{tenant_id}-{i}",
        )


def create_quota_service(db):
    """Create a QuotaService using the current database session."""

    usage_repository = UsageRepository(db)
    subscription_repository = SubscriptionRepository(db)

    return QuotaService(
        usage_repository=usage_repository,
        subscription_repository=subscription_repository,
    )


def test_quota_allows_request_below_limit(db):
    """
    999 existing calls + 1 requested call = 1000.

    The request should be allowed because it reaches,
    but does not exceed, the limit.
    """

    tenant = create_free_tenant(db)

    add_api_usage(
        db=db,
        tenant_id=tenant.id,
        amount=999,
    )

    quota_service = create_quota_service(db)

    quota_service.check_api_call_quota(
        tenant_id=tenant.id,
        requested=1,
    )


def test_quota_allows_request_exactly_at_limit(db):
    """
    998 existing calls + 2 requested calls = 1000.

    The request should also be allowed.
    """

    tenant = create_free_tenant(db)

    add_api_usage(
        db=db,
        tenant_id=tenant.id,
        amount=998,
    )

    quota_service = create_quota_service(db)

    quota_service.check_api_call_quota(
        tenant_id=tenant.id,
        requested=2,
    )


def test_quota_rejects_request_over_limit(db):
    """
    1000 existing calls + 1 requested call = 1001.

    The request must be rejected.
    """

    tenant = create_free_tenant(db)

    add_api_usage(
        db=db,
        tenant_id=tenant.id,
        amount=1_000,
    )

    quota_service = create_quota_service(db)

    with pytest.raises(QuotaExceededError) as error:
        quota_service.check_api_call_quota(
            tenant_id=tenant.id,
            requested=1,
        )

    assert error.value.used == 1_000
    assert error.value.limit == 1_000
    assert error.value.message == "Monthly API call quota exceeded."