import stripe

from app.core.config import settings


class StripeService:
    """
    Handles communication between our backend and Stripe.

    This class keeps Stripe-specific code out of our FastAPI routes.
    """

    def __init__(self) -> None:
        # Configure the Stripe SDK with our test-mode secret key.
        stripe.api_key = settings.stripe_secret_key

    def create_checkout_session(
        self,
        *,
        tenant_id: int,
    ) -> stripe.checkout.Session:
        """
        Create a Stripe Checkout session for the Pro plan.

        The tenant ID is stored in Stripe metadata so that when
        Stripe sends the webhook later, we know which tenant to update.
        """

        session = stripe.checkout.Session.create(
            mode="subscription",
            line_items=[
                {
                    "price": settings.stripe_pro_price_id,
                    "quantity": 1,
                }
            ],
            success_url=(
                "http://127.0.0.1:8000/checkout/success"
            ),
            cancel_url=(
                "http://127.0.0.1:8000/checkout/cancel"
            ),
            metadata={
                "tenant_id": str(tenant_id),
            },
        )

        return session