from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.schemas.usage import GenerateRequest, GenerateResponse
from app.services.background import write_billing_audit
from app.services.billing import BillingService
from app.services.quota import QuotaExceededError


router = APIRouter(
    prefix="/generate",
    tags=["Usage"],
)


@router.post(
    "",
    response_model=GenerateResponse,
)
def generate(
    request: GenerateRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    x_tenant_id: int = Header(...),
    idempotency_key: str = Header(...),
    db: Session = Depends(get_db),
):
    """
    HTTP endpoint for one billable action.

    The route translates business errors into HTTP responses.
    The business workflow itself lives in BillingService.
    """

    billing_service = BillingService(db)

    try:
        event, created, cost = billing_service.record_usage(
            tenant_id=x_tenant_id,
            usage_type=request.usage_type,
            quantity=request.quantity,
            idempotency_key=idempotency_key,
            input_tokens=request.input_tokens,
            cached_input_tokens=request.cached_input_tokens,
            output_tokens=request.output_tokens,
            reasoning_tokens=request.reasoning_tokens,
        )

    except QuotaExceededError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "quota_exceeded",
                "message": error.message,
                "used": error.used,
                "limit": error.limit,
            },
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    # Run the audit job only for a newly created billable event.
    # An idempotent retry should not create another audit entry.
    if created:
        background_tasks.add_task(
            write_billing_audit,
            x_tenant_id,
            event.id,
            cost,
        )

    response.status_code = (
        status.HTTP_201_CREATED
        if created
        else status.HTTP_200_OK
    )

    return GenerateResponse(
        usage_event_id=event.id,
        status="recorded" if created else "already_recorded",
        created=created,
        cost_nano_usd=cost,
    )