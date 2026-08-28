from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.schemas.usage import UsageSummaryResponse
from app.services.usage import UsageService


router = APIRouter(
    prefix="/usage",
    tags=["Usage"],
)


@router.get(
    "",
    response_model=UsageSummaryResponse,
)
def get_usage(
    x_tenant_id: int = Header(...),
    db: Session = Depends(get_db),
):
    """
    Return the tenant's current monthly usage summary.
    """

    usage_service = UsageService(db)

    try:
        return usage_service.get_summary(
            tenant_id=x_tenant_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )