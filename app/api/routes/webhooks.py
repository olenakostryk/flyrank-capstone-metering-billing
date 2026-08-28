import stripe

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import get_db
from app.core.config import settings
from app.repositories.webhooks import WebhookRepository
from app.services.subscription import SubscriptionService


router = APIRouter(
    prefix="/webhooks",
    tags=["Stripe"],
)


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(
        default="",
        alias="Stripe-Signature",
    ),
    db=Depends(get_db),
):
    """
    Receive and process Stripe webhook events.

    The webhook signature is verified before we change any
    application data.
    """

    # Stripe signature verification requires the raw request body.
    payload = await request.body()

    # ---------------------------------------------------------
    # 1. Verify the Stripe signature.
    # ---------------------------------------------------------
    try:
        event = stripe.Webhook.construct_event(
            payload,
            stripe_signature,
            settings.stripe_webhook_secret,
        )

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload.",
        )

    except stripe.error.SignatureVerificationError:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature.",
        )

    event_id = event["id"]
    event_type = event["type"]

    print(
        f"Received Stripe event: "
        f"{event_type} ({event_id})"
    )

    webhook_repository = WebhookRepository(db)

    # ---------------------------------------------------------
    # 2. Check whether this event was already processed.
    # ---------------------------------------------------------
    existing = webhook_repository.get_by_event_id(
        event_id
    )

    if existing is not None:
        print(f"Ignoring duplicate Stripe event: {event_id}")

        return {
            "received": True,
            "duplicate": True,
        }

    # ---------------------------------------------------------
    # 3. Process supported events.
    # ---------------------------------------------------------
    subscription_service = SubscriptionService(db)

    if event_type == "checkout.session.completed":
        session = event["data"]["object"]

        metadata = (
            session["metadata"]
            if "metadata" in session
            else {}
        )

        print(f"Checkout metadata: {metadata}")

        tenant_id = (
            metadata["tenant_id"]
            if "tenant_id" in metadata
            else None
        )

        if tenant_id is None:
            raise HTTPException(
                status_code=400,
                detail="Missing tenant_id in Checkout metadata.",
            )

        subscription_service.activate_pro(
            tenant_id=int(tenant_id),
            stripe_customer_id=(
                session["customer"]
                if "customer" in session
                else None
            ),
            stripe_subscription_id=(
                session["subscription"]
                if "subscription" in session
                else None
            ),
        )

    elif event_type == "customer.subscription.updated":
        stripe_subscription = event["data"]["object"]

        subscription_service.update_from_stripe_subscription(
            stripe_subscription=stripe_subscription,
        )


    elif event_type == "customer.subscription.deleted":
        stripe_subscription = event["data"]["object"]

        subscription_service.cancel_from_stripe(
            stripe_subscription=stripe_subscription,
        )

    # ---------------------------------------------------------
    # 4. Record the event as processed.
    #
    # stripe_event_id is UNIQUE in the database, so a concurrent
    # duplicate cannot be inserted twice.
    # ---------------------------------------------------------
    try:
        webhook_repository.create(
            stripe_event_id=event_id,
            event_type=event_type,
        )

    except IntegrityError:
        db.rollback()

        return {
            "received": True,
            "duplicate": True,
        }

    return {
        "received": True,
        "duplicate": False,
    }