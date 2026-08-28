from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tenant import Tenant


class TenantRepository:
    """Database operations related to tenants."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, tenant_id: int) -> Tenant | None:
        """Return a tenant by ID, or None if it does not exist."""
        statement = select(Tenant).where(Tenant.id == tenant_id)

        return self.db.execute(statement).scalar_one_or_none()

    def create(self, name: str) -> Tenant:
        """Create and persist a new tenant."""
        tenant = Tenant(name=name)

        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)

        return tenant