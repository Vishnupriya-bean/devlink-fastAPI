import pytest
from tests.conftest import client, registered_user

def test_get_me_authenticated(client, registered_user):
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {registered_user['token']}"})
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"

def test_get_user_by_id(client, registered_user):
    user_id = registered_user["user"]["id"]
    response = client.get(f"/api/v1/users/{user_id}")
    assert response.status_code == 200

def test_order_matters_me_route(client, registered_user):
    # GET /users/me should return user, not 422
    response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {registered_user['token']}"})
    assert response.status_code == 200
    assert response.json()["username"] == "testuser"

def test_create_profile(client, registered_user):
    response = client.post("/api/v1/users/me/profile", 
        json={"bio": "Test bio"},
        headers={"Authorization": f"Bearer {registered_user['token']}"}
    )
    assert response.status_code == 201

def test_list_users_with_query_params(client):
    response = client.get("/api/v1/users/?is_active=true")
    assert response.status_code == 200