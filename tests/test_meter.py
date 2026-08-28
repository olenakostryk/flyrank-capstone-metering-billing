from sqlalchemy import func, select

from app.models import Tenant, UsageEvent
from app.repositories.usage import UsageRepository
from app.services.meter import MeterService


def test_same_idempotency_key_creates_only_one_event(db):
    """
    Sending the same billable request twice must create
    exactly one usage event.
    """

    # Create a tenant that owns the usage event.
    tenant = Tenant(name="Test Tenant")

    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    usage_repository = UsageRepository(db)

    meter_service = MeterService(
        db=db,
        usage_repository=usage_repository,
    )

    # First request.
    first_event, first_created = meter_service.record(
        tenant_id=tenant.id,
        usage_type="API_CALL",
        quantity=1,
        idempotency_key="request-123",
    )

    # Retry the same request using the same idempotency key.
    second_event, second_created = meter_service.record(
        tenant_id=tenant.id,
        usage_type="API_CALL",
        quantity=1,
        idempotency_key="request-123",
    )

    # The first request should create a new event.
    assert first_created is True

    # The retry should reuse the existing event.
    assert second_created is False

    # Both requests should refer to exactly the same database row.
    assert first_event.id == second_event.id

    # Count the actual rows in the database.
    statement = select(
        func.count()
    ).select_from(UsageEvent).where(
        UsageEvent.tenant_id == tenant.id
    )

    event_count = db.execute(statement).scalar_one()

    # Most importantly: only ONE usage event exists.
    assert event_count == 1