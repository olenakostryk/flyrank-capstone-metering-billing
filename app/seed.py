from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import Plan


def seed_plans() -> None:
    """
    Create the default Free and Pro plans.

    The function is safe to run multiple times:
    if plans already exist, it does nothing.
    """
    db = SessionLocal()

    try:
        # Query all existing plans from the database.
        existing_plans = db.execute(select(Plan)).scalars().all()

        # Don't insert duplicate plans if the seed has already run.
        if existing_plans:
            print("Plans already seeded.")
            return

        # Define the plans that should exist in our system.
        plans = [
            Plan(
                name="Free",
                api_call_limit=1_000,
                ai_token_limit=100_000,
            ),
            Plan(
                name="Pro",
                api_call_limit=10_000,
                ai_token_limit=1_000_000,
            ),
        ]

        # Add both objects to the current database transaction.
        db.add_all(plans)

        # Save the transaction permanently.
        db.commit()

        print("Seeded Free and Pro plans.")

    finally:
        # Always close the database session,
        # even if an error occurs.
        db.close()


if __name__ == "__main__":
    seed_plans()