import pytest
from app.models.user import User

def test_user_signup_success(client):
    response = client.post("/api/v1/auth/signup", json={
        "email": "farmer.kamau@example.com",
        "username": "kamau254",
        "password": "SecurePassword123!",
        "full_name": "James Kamau",
        "role": "farmer"
    })
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    user = data["user"]
    assert user["email"] == "farmer.kamau@example.com"
    assert user["username"] == "kamau254"
    assert user["full_name"] == "James Kamau"
    assert user["role"] == "farmer"
    assert user["is_active"] is True
    assert "password" not in user
    assert "hashed_password" not in user

def test_user_signup_duplicate_email(client):
    payload = {
        "email": "duplicate@example.com",
        "username": "user1",
        "password": "Password123!"
    }
    res1 = client.post("/api/v1/auth/signup", json=payload)
    assert res1.status_code == 201

    payload2 = {
        "email": "duplicate@example.com",
        "username": "user2",
        "password": "Password123!"
    }
    res2 = client.post("/api/v1/auth/signup", json=payload2)
    assert res2.status_code == 400
    assert "email address already exists" in res2.json()["detail"]

def test_user_signup_duplicate_username(client):
    payload1 = {
        "email": "first@example.com",
        "username": "unique_username",
        "password": "Password123!"
    }
    res1 = client.post("/api/v1/auth/signup", json=payload1)
    assert res1.status_code == 201

    payload2 = {
        "email": "second@example.com",
        "username": "unique_username",
        "password": "Password123!"
    }
    res2 = client.post("/api/v1/auth/signup", json=payload2)
    assert res2.status_code == 400
    assert "Username is already taken" in res2.json()["detail"]

def test_user_signup_cannot_link_farmer_record(client, auth_client):
    farmer_res = auth_client.post("/api/v1/farmers/", json={
        "national_id": "11223344",
        "first_name": "Mary",
        "last_name": "Wambui",
        "phone_number": "+254711998877",
        "county": "Nyeri",
        "sub_county": "Tetu"
    })
    assert farmer_res.status_code == 201
    farmer_id = farmer_res.json()["id"]

    signup_res = client.post("/api/v1/auth/signup", json={
        "email": "mary.wambui@example.com",
        "username": "marywambui",
        "password": "Password123!",
        "full_name": "Mary Wambui",
        "farmer_id": farmer_id
    })
    assert signup_res.status_code == 400
    assert "assigned by an administrator" in signup_res.json()["detail"]

def test_user_signup_cannot_attach_farmer_id(client):
    signup_res = client.post("/api/v1/auth/signup", json={
        "email": "ghost@example.com",
        "username": "ghostuser",
        "password": "Password123!",
        "farmer_id": 99999
    })
    assert signup_res.status_code == 400
    assert "assigned by an administrator" in signup_res.json()["detail"]

@pytest.mark.parametrize("role", ["loan_officer", "admin"])
def test_public_signup_cannot_assign_privileged_role(client, role):
    response = client.post("/api/v1/auth/signup", json={
        "email": f"{role}@example.com",
        "username": f"{role}_signup",
        "password": "Password123!",
        "role": role,
    })
    assert response.status_code == 400
    assert "limited to the farmer role" in response.json()["detail"]

def test_user_login_with_email_and_username(client):
    signup_res = client.post("/api/v1/auth/signup", json={
        "email": "login_test@example.com",
        "username": "login_tester",
        "password": "CorrectPassword123!"
    })
    assert signup_res.status_code == 201

    # Login with email
    email_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "login_test@example.com",
        "password": "CorrectPassword123!"
    })
    assert email_login.status_code == 200
    assert "access_token" in email_login.json()
    assert email_login.json()["user"]["email"] == "login_test@example.com"

    # Login with username
    username_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "login_tester",
        "password": "CorrectPassword123!"
    })
    assert username_login.status_code == 200
    assert "access_token" in username_login.json()

def test_user_login_invalid_credentials(client):
    client.post("/api/v1/auth/signup", json={
        "email": "security@example.com",
        "username": "security_test",
        "password": "CorrectPassword123!"
    })

    # Wrong password
    bad_pass = client.post("/api/v1/auth/login", json={
        "username_or_email": "security@example.com",
        "password": "WrongPassword123!"
    })
    assert bad_pass.status_code == 401
    assert "Incorrect" in bad_pass.json()["detail"]

    # Non-existent user
    no_user = client.post("/api/v1/auth/login", json={
        "username_or_email": "nonexistent@example.com",
        "password": "Password123!"
    })
    assert no_user.status_code == 401

def test_oauth2_token_endpoint(client):
    client.post("/api/v1/auth/signup", json={
        "email": "oauth@example.com",
        "username": "oauth_user",
        "password": "SecretPassword123!"
    })

    token_res = client.post(
        "/api/v1/auth/token",
        data={"username": "oauth_user", "password": "SecretPassword123!"}
    )
    assert token_res.status_code == 200
    assert "access_token" in token_res.json()
    assert token_res.json()["token_type"] == "bearer"

def test_get_current_user_profile(client):
    signup_res = client.post("/api/v1/auth/signup", json={
        "email": "me@example.com",
        "username": "current_me",
        "password": "Password123!",
        "full_name": "Me User"
    })
    token = signup_res.json()["access_token"]

    # Valid token
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "current_me"

    # Missing token
    unauth_res = client.get("/api/v1/auth/me")
    assert unauth_res.status_code == 401

    # Invalid token
    fake_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.fake.token"}
    )
    assert fake_res.status_code == 401

def test_update_current_user_and_change_password(client):
    signup_res = client.post("/api/v1/auth/signup", json={
        "email": "update_me@example.com",
        "username": "updatable",
        "password": "OldPassword123!"
    })
    token = signup_res.json()["access_token"]

    # Update full name and password
    update_res = client.put(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Updated Name",
            "password": "BrandNewPassword456!"
        }
    )
    assert update_res.status_code == 200
    assert update_res.json()["full_name"] == "Updated Name"

    # Old password fails
    old_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "updatable",
        "password": "OldPassword123!"
    })
    assert old_login.status_code == 401

    # New password works
    new_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "updatable",
        "password": "BrandNewPassword456!"
    })
    assert new_login.status_code == 200
