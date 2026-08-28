from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import Plan, Subscription, Tenant


def seed_database() -> None:
    db = SessionLocal()

    try:
        # Create the Free plan if it does not exist.
        free_plan = db.execute(
            select(Plan).where(Plan.name == "Free")
        ).scalar_one_or_none()

        if free_plan is None:
            free_plan = Plan(
                name="Free",
                api_call_limit=1_000,
                ai_token_limit=100_000,
            )
            db.add(free_plan)

        # Create the Pro plan if it does not exist.
        pro_plan = db.execute(
            select(Plan).where(Plan.name == "Pro")
        ).scalar_one_or_none()

        if pro_plan is None:
            pro_plan = Plan(
                name="Pro",
                api_call_limit=10_000,
                ai_token_limit=1_000_000,
            )
            db.add(pro_plan)

        db.commit()

        # Create a demo tenant if it does not exist.
        tenant = db.execute(
            select(Tenant).where(Tenant.name == "Demo Tenant")
        ).scalar_one_or_none()

        if tenant is None:
            tenant = Tenant(name="Demo Tenant")
            db.add(tenant)
            db.commit()
            db.refresh(tenant)

        # Give the demo tenant a Free subscription
        # if it doesn't already have one.
        subscription = db.execute(
            select(Subscription).where(
                Subscription.tenant_id == tenant.id
            )
        ).scalar_one_or_none()

        if subscription is None:
            subscription = Subscription(
                tenant_id=tenant.id,
                plan_id=free_plan.id,
                status="active",
            )
            db.add(subscription)
            db.commit()

        print(f"Demo tenant ID: {tenant.id}")

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()