from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Provide one database session for an HTTP request.
    The session is always closed when the request finishes.
    """

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()