# Automated Test Suite

## Setup
1. Copy this whole `tests/` folder into your project root (same level as `app.py`)
2. Install pytest:  `pip install pytest`

## Run all tests
```
pytest -v
```

## Run a specific file
```
pytest tests/test_auth.py -v
```

## What's covered
- test_auth.py — signup, login, logout, rate limiting
- test_roles.py — role permissions (Admin/NDMA/Rescue 1122/Public User boundaries)
- test_admin_features.py — rescue teams, notifications, reports, admin pages
- test_csrf.py — CSRF token protection on state-changing actions

34 tests total, all passing against the current app.py.
