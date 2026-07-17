"""
Tests that each role can only access what it's supposed to.

Note on pattern: after signup(), the new account is auto-logged-in.
To switch back to an already-created account, just call login() again —
it overwrites the session, so there's no need to log out first (and
logging out a non-staff session would fail CSRF token lookup anyway,
since /admin — where the token lives — is staff-only).
"""
from conftest import signup, login, get_csrf_token


def test_admin_can_access_admin_panel(client):
    signup(client, "Admin One", "admin@test.com")
    res = client.get('/admin')
    assert res.status_code == 200


def test_public_user_blocked_from_admin_panel(client):
    signup(client, "Admin One", "admin@test.com")
    signup(client, "Public Person", "public@test.com")
    res = client.get('/admin')
    assert res.status_code == 403


def test_public_user_can_access_dashboard(client):
    signup(client, "Admin One", "admin@test.com")
    signup(client, "Public Person", "public@test.com")
    res = client.get('/dashboard')
    assert res.status_code == 200


def test_logged_out_user_redirected_from_dashboard(client):
    res = client.get('/dashboard')
    assert res.status_code == 302  # redirect to /login


def test_admin_can_promote_user_role(client, db):
    signup(client, "Admin One", "admin@test.com")
    signup(client, "Future NDMA", "ndma@test.com")  # now Public User, auto-logged-in

    login(client, "admin@test.com")  # switches session back to Admin
    token = get_csrf_token(client)

    with db.app.app_context():
        target_id = db.User.query.filter_by(email="ndma@test.com").first().id

    res = client.post(f'/api/admin/users/{target_id}/role',
                       json={'role': 'NDMA'}, headers={'X-CSRF-Token': token})
    assert res.status_code == 200

    with db.app.app_context():
        assert db.User.query.filter_by(email="ndma@test.com").first().role == 'NDMA'


def test_ndma_can_reach_staff_pages_but_not_admin_only_pages(client, db):
    signup(client, "Admin One", "admin@test.com")
    signup(client, "Future NDMA", "ndma@test.com")

    login(client, "admin@test.com")
    token = get_csrf_token(client)
    with db.app.app_context():
        target_id = db.User.query.filter_by(email="ndma@test.com").first().id
    client.post(f'/api/admin/users/{target_id}/role', json={'role': 'NDMA'}, headers={'X-CSRF-Token': token})

    login(client, "ndma@test.com")  # switch session to the now-NDMA user

    # NDMA should be able to reach general staff tools
    assert client.get('/admin/teams').status_code == 200
    assert client.get('/admin/notifications').status_code == 200

    # NDMA should NOT reach Admin-only tools
    assert client.get('/admin/users').status_code == 403
    assert client.get('/admin/audit-logs').status_code == 403


def test_admin_cannot_deactivate_own_account(client, db):
    signup(client, "Admin One", "admin@test.com")
    token = get_csrf_token(client)
    with db.app.app_context():
        admin_id = db.User.query.filter_by(email="admin@test.com").first().id
    res = client.post(f'/api/admin/users/{admin_id}/toggle-active', headers={'X-CSRF-Token': token})
    assert res.status_code == 400


def test_deactivated_user_loses_access(client, db):
    signup(client, "Admin One", "admin@test.com")
    signup(client, "Target User", "target@test.com")

    login(client, "admin@test.com")
    token = get_csrf_token(client)
    with db.app.app_context():
        target_id = db.User.query.filter_by(email="target@test.com").first().id
    client.post(f'/api/admin/users/{target_id}/toggle-active', headers={'X-CSRF-Token': token})

    # deactivated user should be rejected on login
    res = login(client, "target@test.com")
    assert res.status_code == 403
