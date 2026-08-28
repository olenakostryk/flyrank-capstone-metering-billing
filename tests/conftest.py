import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.api.dependencies import get_db


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://metering_user:metering_password@localhost:5434/metering_test",
)

engine = create_engine(TEST_DATABASE_URL)


@pytest.fixture
def db() -> Session:
    """
    Create the schema for a test and remove it afterward.
    """

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def override_database(db):
    """
    Make FastAPI use the same test database session
    instead of the development database.
    """

    def get_test_db():
        yield db

    from app.main import app

    app.dependency_overrides[get_db] = get_test_db

    yield

    app.dependency_overrides.clear()