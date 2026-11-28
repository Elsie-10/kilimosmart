import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models
from app.main import app as fastapi_app
from app.core.database import Base, get_db
from app.services.account_service import create_trusted_account

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

fastapi_app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_database():
    fastapi_app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(autouse=True)
def setup_db(setup_database):
    yield

@pytest.fixture
def client():
    return TestClient(fastapi_app)

@pytest.fixture
def auth_client():
    c = TestClient(fastapi_app)
    db = TestingSessionLocal()
    try:
        create_trusted_account(
            db,
            email="test.operator@kilimo.ke",
            username="test_operator",
            password="TestPassword123!",
            role="loan_officer",
            full_name="Test Operator",
        )
    finally:
        db.close()
    res = c.post("/api/v1/auth/login", json={
        "username_or_email": "test.operator@kilimo.ke",
        "password": "TestPassword123!",
    })
    token = res.json()["access_token"]
    c.headers.update({"Authorization": f"Bearer {token}"})
    return c


@pytest.fixture
def admin_client():
    c = TestClient(fastapi_app)
    db = TestingSessionLocal()
    try:
        create_trusted_account(
            db,
            email="test.admin@kilimo.ke",
            username="test_admin",
            password="TestPassword123!",
            role="admin",
            full_name="Test Admin",
        )
    finally:
        db.close()
    res = c.post("/api/v1/auth/login", json={
        "username_or_email": "test.admin@kilimo.ke",
        "password": "TestPassword123!",
    })
    token = res.json()["access_token"]
    c.headers.update({"Authorization": f"Bearer {token}"})
    return c

@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
