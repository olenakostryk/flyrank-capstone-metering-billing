from fastapi.testclient import TestClient

from app.main import app
from app.models import Plan, Subscription, Tenant, UsageEvent


client = TestClient(app)


def create_tenant_with_usage(db):
    """Create a Free tenant with deterministic usage data."""

    plan = Plan(
        name="Free",
        api_call_limit=1_000,
        ai_token_limit=100_000,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    tenant = Tenant(name="Usage Test Tenant")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=plan.id,
        status="active",
    )
    db.add(subscription)

    db.add(
        UsageEvent(
            tenant_id=tenant.id,
            usage_type="API_CALL",
            quantity=10,
            idempotency_key="usage-api-1",
        )
    )

    db.add(
        UsageEvent(
            tenant_id=tenant.id,
            usage_type="AI_TOKENS",
            quantity=1_800,
            idempotency_key="usage-ai-1",
            input_tokens=1_000,
            cached_input_tokens=200,
            output_tokens=500,
            reasoning_tokens=100,
        )
    )

    db.commit()

    return tenant


def test_get_usage_returns_monthly_rollup(db):
    tenant = create_tenant_with_usage(db)

    response = client.get(
        "/usage",
        headers={
            "X-Tenant-ID": str(tenant.id),
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["api_calls_used"] == 10
    assert data["api_calls_limit"] == 1_000

    assert data["ai_tokens_used"] == 1_800
    assert data["ai_tokens_limit"] == 100_000

    assert data["cost_nano_usd"] == 1_746_000