"""
Tests for signup, login, logout, and rate limiting.
"""
from conftest import signup, login


def test_first_signup_becomes_admin(client):
    res = signup(client, "Admin One", "admin@test.com")
    assert res.status_code == 201
    data = res.get_json()
    assert data['role'] == 'Admin'


def test_second_signup_becomes_public_user(client):
    signup(client, "Admin One", "admin@test.com")
    client.post('/api/logout')  # no CSRF needed here since it will 403 — fine, session clears client-side test only cares about next signup
    res = signup(client, "Regular Person", "public@test.com")
    assert res.status_code == 201
    assert res.get_json()['role'] == 'Public User'


def test_signup_rejects_short_password(client):
    res = signup(client, "Weak Pass", "weak@test.com", password="1234")
    assert res.status_code == 400


def test_signup_rejects_invalid_email(client):
    res = client.post('/api/signup', json={'name': 'X', 'email': 'not-an-email', 'password': 'password123'})
    assert res.status_code == 400


def test_signup_rejects_duplicate_email(client):
    signup(client, "First", "dupe@test.com")
    res = signup(client, "Second", "dupe@test.com")
    assert res.status_code == 409


def test_login_with_correct_password_succeeds(client):
    signup(client, "Admin One", "admin@test.com")
    res = login(client, "admin@test.com", "password123")
    assert res.status_code == 200


def test_login_with_wrong_password_fails(client):
    signup(client, "Admin One", "admin@test.com")
    res = login(client, "admin@test.com", "wrongpassword")
    assert res.status_code == 401


def test_login_nonexistent_user_fails(client):
    res = login(client, "ghost@test.com", "password123")
    assert res.status_code == 401


def test_repeated_bad_logins_get_rate_limited(client):
    signup(client, "Admin One", "admin@test.com")
    statuses = []
    for _ in range(12):
        res = login(client, "admin@test.com", "wrongpassword")
        statuses.append(res.status_code)
    assert 429 in statuses, "Expected rate limiting (429) after repeated failed logins"
