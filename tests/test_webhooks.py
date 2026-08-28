import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.models import ProcessedWebhookEvent


client = TestClient(app)


def make_stripe_signature(payload: bytes, secret: str, timestamp: int) -> str:
    """
    Create a Stripe-style test signature.

    Stripe signs:
        timestamp + "." + raw_payload
    using HMAC-SHA256.
    """

    signed_payload = f"{timestamp}.".encode() + payload

    signature = hmac.new(
        secret.encode(),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    return f"t={timestamp},v1={signature}"


def test_invalid_webhook_signature_returns_400(db):
    """
    A webhook with an invalid signature must be rejected.
    """

    payload = json.dumps(
        {
            "id": "evt_fake_invalid_signature",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "metadata": {
                        "tenant_id": "1",
                    }
                }
            },
        }
    ).encode()

    response = client.post(
        "/webhooks/stripe",
        content=payload,
        headers={
            "Stripe-Signature": "invalid-signature",
        },
    )

    assert response.status_code == 400

    assert (
        db.query(ProcessedWebhookEvent).count()
        == 0
    )


def test_duplicate_webhook_is_ignored(db):
    """
    Delivering the same valid Stripe event twice should process
    it once and treat the second delivery as a duplicate.
    """

    payload = json.dumps(
        {
            "id": "evt_test_duplicate_123",
            "type": "payment_intent.created",
            "data": {
                "object": {
                    "id": "pi_test_123",
                }
            },
        }
    ).encode()

    timestamp = 1_800_000_000

    signed_header = make_stripe_signature(
        payload=payload,
        secret=settings.stripe_webhook_secret,
        timestamp=timestamp,
    )

    headers = {
        "Stripe-Signature": signed_header,
    }

    first = client.post(
        "/webhooks/stripe",
        content=payload,
        headers=headers,
    )

    second = client.post(
        "/webhooks/stripe",
        content=payload,
        headers=headers,
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["duplicate"] is False
    assert second.json()["duplicate"] is True

    assert (
        db.query(ProcessedWebhookEvent)
        .filter(
            ProcessedWebhookEvent.stripe_event_id
            == "evt_test_duplicate_123"
        )
        .count()
        == 1
    )

def test_checkout_completed_upgrades_tenant_to_pro(db):
    """
    A valid checkout.session.completed event should change
    the tenant's subscription from Free to Pro.
    """

    from app.models import Plan, Subscription, Tenant

    # Create Free plan.
    free_plan = Plan(
        name="Free",
        api_call_limit=1_000,
        ai_token_limit=100_000,
    )

    # Create Pro plan.
    pro_plan = Plan(
        name="Pro",
        api_call_limit=10_000,
        ai_token_limit=1_000_000,
    )

    db.add_all([free_plan, pro_plan])
    db.commit()

    # Create tenant.
    tenant = Tenant(name="Stripe Test Tenant")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    # Start the tenant on Free.
    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=free_plan.id,
        status="active",
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    # Build a fake Stripe checkout.session.completed event.
    payload = json.dumps(
        {
            "id": "evt_checkout_upgrade_123",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_upgrade_123",
                    "customer": "cus_test_123",
                    "subscription": "sub_test_123",
                    "metadata": {
                        "tenant_id": str(tenant.id),
                    },
                }
            },
        }
    ).encode()

    timestamp = 1_800_000_000

    signed_header = make_stripe_signature(
        payload=payload,
        secret=settings.stripe_webhook_secret,
        timestamp=timestamp,
    )

    response = client.post(
        "/webhooks/stripe",
        content=payload,
        headers={
            "Stripe-Signature": signed_header,
        },
    )

    assert response.status_code == 200
    assert response.json()["duplicate"] is False

    # Reload the subscription from the database.
    db.refresh(subscription)

    # The webhook should have upgraded the tenant to Pro.
    assert subscription.plan_id == pro_plan.id
    assert subscription.status == "active"

    assert (
        subscription.stripe_customer_id
        == "cus_test_123"
    )

    assert (
        subscription.stripe_subscription_id
        == "sub_test_123"
    )

    # The event should also have been recorded as processed.
    processed = db.query(ProcessedWebhookEvent).filter(
        ProcessedWebhookEvent.stripe_event_id
        == "evt_checkout_upgrade_123"
    ).one()

    assert processed.event_type == "checkout.session.completed"

def test_subscription_updated_syncs_local_subscription(db):
    """
    A customer.subscription.updated event should synchronize
    the local subscription status and billing period.
    """

    from datetime import datetime, timezone

    from app.models import Plan, Subscription, Tenant

    # Create plans.
    free_plan = Plan(
        name="Free",
        api_call_limit=1_000,
        ai_token_limit=100_000,
    )

    pro_plan = Plan(
        name="Pro",
        api_call_limit=10_000,
        ai_token_limit=1_000_000,
    )

    db.add_all([free_plan, pro_plan])
    db.commit()

    # Create tenant.
    tenant = Tenant(name="Stripe Update Test Tenant")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    # The tenant is already subscribed to Pro.
    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=pro_plan.id,
        status="active",
        stripe_customer_id="cus_test_456",
        stripe_subscription_id="sub_test_456",
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    new_period_start = 1_800_000_000
    new_period_end = 1_802_592_000

    payload = json.dumps(
        {
            "id": "evt_subscription_update_123",
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "id": "sub_test_456",
                    "status": "past_due",
                    "current_period_start": new_period_start,
                    "current_period_end": new_period_end,
                }
            },
        }
    ).encode()

    timestamp = 1_800_000_100

    signed_header = make_stripe_signature(
        payload=payload,
        secret=settings.stripe_webhook_secret,
        timestamp=timestamp,
    )

    response = client.post(
        "/webhooks/stripe",
        content=payload,
        headers={
            "Stripe-Signature": signed_header,
        },
    )

    assert response.status_code == 200
    assert response.json()["duplicate"] is False

    db.refresh(subscription)

    assert subscription.status == "past_due"

    assert subscription.current_period_start == (
        datetime.fromtimestamp(
            new_period_start,
            tz=timezone.utc,
        )
    )

    assert subscription.current_period_end == (
        datetime.fromtimestamp(
            new_period_end,
            tz=timezone.utc,
        )
    )

    processed = (
        db.query(ProcessedWebhookEvent)
        .filter(
            ProcessedWebhookEvent.stripe_event_id
            == "evt_subscription_update_123"
        )
        .one()
    )

    assert processed.event_type == "customer.subscription.updated"

def test_subscription_deleted_marks_subscription_canceled(db):
    """
    A customer.subscription.deleted event should mark the local
    subscription as canceled.
    """

    from app.models import Plan, Subscription, Tenant

    pro_plan = Plan(
        name="Pro",
        api_call_limit=10_000,
        ai_token_limit=1_000_000,
    )

    db.add(pro_plan)
    db.commit()

    tenant = Tenant(name="Stripe Delete Test Tenant")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    subscription = Subscription(
        tenant_id=tenant.id,
        plan_id=pro_plan.id,
        status="active",
        stripe_customer_id="cus_test_delete",
        stripe_subscription_id="sub_test_delete",
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    payload = json.dumps(
        {
            "id": "evt_subscription_deleted_123",
            "type": "customer.subscription.deleted",
            "data": {
                "object": {
                    "id": "sub_test_delete",
                    "status": "canceled",
                }
            },
        }
    ).encode()

    timestamp = 1_800_000_200

    signed_header = make_stripe_signature(
        payload=payload,
        secret=settings.stripe_webhook_secret,
        timestamp=timestamp,
    )

    response = client.post(
        "/webhooks/stripe",
        content=payload,
        headers={
            "Stripe-Signature": signed_header,
        },
    )

    assert response.status_code == 200
    assert response.json()["duplicate"] is False

    db.refresh(subscription)

    assert subscription.status == "canceled"

    processed = (
        db.query(ProcessedWebhookEvent)
        .filter(
            ProcessedWebhookEvent.stripe_event_id
            == "evt_subscription_deleted_123"
        )
        .one()
    )

    assert (
        processed.event_type
        == "customer.subscription.deleted"
    )