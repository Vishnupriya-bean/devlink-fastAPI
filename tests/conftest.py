import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.engine import get_session, engine
from app.models.models import User
from app.core.dependencies import reset_rate_limits
from app.core.security import hash_password
from sqlmodel import Session, SQLModel
from sqlalchemy import text

@pytest.fixture
def client():
    # Override get_session dependency to use test DB
    with Session(engine) as session:
        session.exec(text("PRAGMA foreign_keys = OFF"))
        SQLModel.metadata.drop_all(engine)
        SQLModel.metadata.create_all(engine)
        session.exec(text("PRAGMA foreign_keys = ON"))
        session.commit()
    
    def override_get_session():
        with Session(engine) as session:
            yield session
    
    reset_rate_limits()
    app.dependency_overrides[get_session] = override_get_session
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def registered_user(client: TestClient):
    response = client.post("/api/v1/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    })
    assert response.status_code == 201
    user_data = response.json()
    
    # Login to get token
    login_response = client.post("/api/v1/auth/token", data={
        "username": "testuser",
        "password": "testpass123"
    })
    token = login_response.json()["access_token"]
    return {"user": user_data, "token": token}