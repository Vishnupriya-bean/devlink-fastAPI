import pytest
from tests.conftest import client, registered_user

def test_create_project(client, registered_user):
    response = client.post("/api/v1/projects/", 
        json={"title": "Test Project", "description": "Test description"},
        headers={"Authorization": f"Bearer {registered_user['token']}"}
    )
    assert response.status_code == 201

def test_list_projects_with_search(client):
    response = client.get("/api/v1/projects/?search=test")
    assert response.status_code == 200

def test_deprecated_q_param_still_works(client):
    response = client.get("/api/v1/projects/?q=test")
    assert response.status_code == 200

def test_star_project(client, registered_user):
    # Create project first
    response = client.post("/api/v1/projects/", 
        json={"title": "Star Test", "description": "Desc"},
        headers={"Authorization": f"Bearer {registered_user['token']}"}
    )
    project_id = response.json()["id"]
    star_response = client.post(f"/api/v1/projects/{project_id}/star")
    assert star_response.status_code == 200

def test_rate_limiting(client, registered_user):
    # Create project first
    response = client.post("/api/v1/projects/", 
        json={"title": "Rate Test", "description": "Desc"},
        headers={"Authorization": f"Bearer {registered_user['token']}"}
    )
    project_id = response.json()["id"]
    # Assuming rate limit is 30 per minute
    for i in range(35):
        star_response = client.post(f"/api/v1/projects/{project_id}/star")
        if i < 30:
            assert star_response.status_code == 200
        else:
            assert star_response.status_code == 429