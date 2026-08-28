from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.schemas.usage import CheckoutResponse
from app.services.stripe_service import StripeService


router = APIRouter(
    prefix="/checkout",
    tags=["Stripe"],
)


@router.post(
    "",
    response_model=CheckoutResponse,
)
def create_checkout(
    x_tenant_id: int = Header(...),
    db: Session = Depends(get_db),
):
    """
    Create a Stripe Checkout session for upgrading to Pro.
    """

    # We currently use X-Tenant-ID as temporary development
    # authentication.
    #
    # Later this will be replaced by real authentication.

    try:
        stripe_service = StripeService()

        session = stripe_service.create_checkout_session(
            tenant_id=x_tenant_id,
        )

        return CheckoutResponse(
            checkout_url=session.url,
            session_id=session.id,
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

@router.get("/success")
def checkout_success():
    """
    Simple local success page after Stripe Checkout.
    """

    return {
        "status": "success",
        "message": "Checkout completed successfully.",
    }


@router.get("/cancel")
def checkout_cancel():
    """
    Simple local cancellation page if Checkout is abandoned.
    """

    return {
        "status": "cancelled",
        "message": "Checkout was cancelled.",
    }