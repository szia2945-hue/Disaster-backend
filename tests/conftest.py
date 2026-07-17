"""
Shared pytest fixtures for the Disaster Response System test suite.

HOW TO USE:
1. Copy this whole `tests/` folder into your project root (same level as app.py).
2. Run:  pip install pytest
3. Run:  pytest -v
   (run from the project root, so `import app` finds your app.py)

These tests use a throwaway SQLite database and don't touch your real
users.db — they reset the schema before each test file runs.
"""
import sys
import os
import pytest

# Make sure "import app" finds the app.py in the project root,
# regardless of where pytest is invoked from.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app as flask_app_module


@pytest.fixture()
def app():
    """The Flask app object, configured for testing.

    Note: alerts_collection is forced to None here so tests don't spend
    30+ seconds retrying a MongoDB connection that isn't available in a
    test environment. Your app already has graceful fallbacks for this
    (empty lists / controlled error responses), which these tests verify.

    The rate limiter is also reset between tests — otherwise a test that
    intentionally trips rate limiting would leave every later test
    blocked too, since Flask-Limiter's in-memory store persists for the
    life of the app object (which pytest reuses across tests).
    """
    flask_app_module.app.config.update(TESTING=True)
    flask_app_module.alerts_collection = None
    flask_app_module.limiter.reset()
    with flask_app_module.app.app_context():
        flask_app_module.db_sql.drop_all()
        flask_app_module.db_sql.create_all()
    yield flask_app_module.app


@pytest.fixture()
def client(app):
    """A fresh Flask test client with a clean database for each test."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Direct access to the db_sql object and models, for setup/assertions."""
    return flask_app_module


def get_csrf_token(client):
    """Admin-panel pages render a CSRF token into the page via a
    context processor. Pull it out of any authenticated admin page
    so tests can send it back on POST/DELETE requests."""
    import re
    res = client.get('/admin')
    html = res.get_data(as_text=True)
    match = re.search(r'window\.CSRF_TOKEN = "([a-f0-9]+)"', html)
    assert match, "Could not find CSRF token on /admin — is a staff user logged in?"
    return match.group(1)


def signup(client, name, email, password="password123"):
    return client.post('/api/signup', json={'name': name, 'email': email, 'password': password})


def login(client, email, password="password123"):
    return client.post('/api/login', json={'email': email, 'password': password})
