from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.models import UsageEvent


def fill_api_quota(tenant_id: int, target: int) -> None:
    """
    Add API usage events until the tenant reaches the target count.

    This is a demo/testing utility, not production billing logic.
    """
    db = SessionLocal()

    try:
        current = db.execute(
            select(UsageEvent)
            .where(
                UsageEvent.tenant_id == tenant_id,
                UsageEvent.usage_type == "API_CALL",
            )
        ).scalars().all()

        current_count = sum(event.quantity for event in current)

        if current_count >= target:
            print(
                f"Tenant {tenant_id} already has "
                f"{current_count} API calls."
            )
            return

        events_needed = target - current_count

        for index in range(events_needed):
            db.add(
                UsageEvent(
                    tenant_id=tenant_id,
                    usage_type="API_CALL",
                    quantity=1,
                    idempotency_key=(
                        f"demo-fill-{tenant_id}-{current_count + index}"
                    ),
                )
            )

        db.commit()

        print(
            f"Tenant {tenant_id} now has approximately "
            f"{target} API calls."
        )

    finally:
        db.close()


if __name__ == "__main__":
    fill_api_quota(
        tenant_id=1,
        target=999,
    )