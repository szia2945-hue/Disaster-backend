"""
Tests specifically for CSRF protection on state-changing admin actions.
"""
from conftest import signup, login, get_csrf_token


def test_logout_without_csrf_token_is_rejected(client):
    signup(client, "Admin One", "admin@test.com")
    res = client.post('/api/logout')
    assert res.status_code == 403


def test_logout_with_valid_csrf_token_succeeds(client):
    signup(client, "Admin One", "admin@test.com")
    token = get_csrf_token(client)
    res = client.post('/api/logout', headers={'X-CSRF-Token': token})
    assert res.status_code == 200


def test_wrong_csrf_token_is_rejected(client):
    signup(client, "Admin One", "admin@test.com")
    res = client.post('/api/logout', headers={'X-CSRF-Token': 'totally-made-up-token'})
    assert res.status_code == 403


def test_signup_and_login_do_not_require_csrf_token(client):
    """Login/signup are intentionally exempt — there's no session to protect yet."""
    res = signup(client, "No Token Needed", "notoken@test.com")
    assert res.status_code == 201
