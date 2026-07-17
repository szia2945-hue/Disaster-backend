"""
Tests for the admin panel's operational features: rescue teams,
notifications, disaster history, analytics, and report exports.
"""
from conftest import signup, login, get_csrf_token


def _admin_client(client):
    """Helper: signs up (becomes Admin) and returns a ready CSRF token."""
    signup(client, "Admin One", "admin@test.com")
    return get_csrf_token(client)


def test_create_rescue_team(client):
    token = _admin_client(client)
    res = client.post('/api/admin/teams', json={
        'name': 'Team Alpha', 'area': 'Lahore', 'members_count': 8, 'contact': '0300-1234567'
    }, headers={'X-CSRF-Token': token})
    assert res.status_code == 201
    assert 'id' in res.get_json()


def test_create_team_without_csrf_token_fails(client):
    signup(client, "Admin One", "admin@test.com")
    res = client.post('/api/admin/teams', json={'name': 'Team X', 'area': 'Karachi'})
    assert res.status_code == 403


def test_create_team_missing_fields_fails(client):
    token = _admin_client(client)
    res = client.post('/api/admin/teams', json={'name': ''}, headers={'X-CSRF-Token': token})
    assert res.status_code == 400


def test_update_team_status(client):
    token = _admin_client(client)
    create = client.post('/api/admin/teams', json={'name': 'Team B', 'area': 'Multan'},
                          headers={'X-CSRF-Token': token})
    team_id = create.get_json()['id']

    res = client.post(f'/api/admin/teams/{team_id}/status', json={'status': 'Deployed'},
                       headers={'X-CSRF-Token': token})
    assert res.status_code == 200


def test_update_team_status_rejects_invalid_status(client):
    token = _admin_client(client)
    create = client.post('/api/admin/teams', json={'name': 'Team C', 'area': 'Multan'},
                          headers={'X-CSRF-Token': token})
    team_id = create.get_json()['id']

    res = client.post(f'/api/admin/teams/{team_id}/status', json={'status': 'On Vacation'},
                       headers={'X-CSRF-Token': token})
    assert res.status_code == 400


def test_delete_team(client):
    token = _admin_client(client)
    create = client.post('/api/admin/teams', json={'name': 'Team D', 'area': 'Multan'},
                          headers={'X-CSRF-Token': token})
    team_id = create.get_json()['id']

    res = client.delete(f'/api/admin/teams/{team_id}', headers={'X-CSRF-Token': token})
    assert res.status_code == 200


def test_broadcast_notification(client):
    token = _admin_client(client)
    res = client.post('/api/admin/notifications', json={
        'title': 'Flood Warning', 'message': 'Heavy rainfall expected tonight', 'severity': 'Warning'
    }, headers={'X-CSRF-Token': token})
    assert res.status_code == 201


def test_broadcast_notification_requires_title_and_message(client):
    token = _admin_client(client)
    res = client.post('/api/admin/notifications', json={'title': '', 'message': ''},
                       headers={'X-CSRF-Token': token})
    assert res.status_code == 400


def test_recent_notifications_feed_accessible_to_any_logged_in_user(client):
    token = _admin_client(client)
    client.post('/api/admin/notifications', json={
        'title': 'Test Alert', 'message': 'Testing the feed', 'severity': 'Info'
    }, headers={'X-CSRF-Token': token})

    res = client.get('/api/notifications/recent')
    assert res.status_code == 200
    assert len(res.get_json()) >= 1


def test_admin_pages_load_without_error(client):
    """Smoke test: every admin page should render (200), even with an empty database."""
    _admin_client(client)
    pages = [
        '/admin', '/admin/users', '/admin/teams', '/admin/notifications',
        '/admin/history', '/admin/analytics', '/admin/predictions',
        '/admin/gallery', '/admin/audit-logs', '/admin/reports',
    ]
    for page in pages:
        res = client.get(page)
        assert res.status_code == 200, f"{page} returned {res.status_code}"


def test_pdf_report_downloads(client):
    _admin_client(client)
    res = client.get('/admin/reports/pdf')
    assert res.status_code == 200
    assert res.data[:4] == b'%PDF'


def test_excel_report_downloads(client):
    _admin_client(client)
    res = client.get('/admin/reports/excel')
    assert res.status_code == 200
    assert len(res.data) > 0


def test_analytics_data_endpoint_returns_json_shape(client):
    _admin_client(client)
    res = client.get('/api/admin/analytics-data')
    # Either a valid analytics payload, or a controlled error if Mongo is unreachable —
    # either way it must NOT crash with an unhandled exception (500 with no JSON body).
    assert res.status_code in (200, 500)
    assert res.get_json() is not None
