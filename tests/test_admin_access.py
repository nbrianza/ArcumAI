# Copyright (c) 2026 Nicolas Brianza
# Licensed under the MIT License. See LICENSE file in the project root.
"""Developer tests for #85, /admin part: the page and its actions read the role from
the users file, not from the role cached in the session at login. The closures of
the page have no browser test, so a static check makes sure each action calls the
guard first. Synthetic users only.
"""
from __future__ import annotations

import inspect
import re
from types import SimpleNamespace

import pytest

from src import auth
from src.ui import admin

USERS = {
    "admin1": {"role": "ADMIN"},
    "demoted1": {"role": "LEGAL"},
    "norole1": {},
    "broken1": "not a dict",
}


@pytest.fixture
def users(monkeypatch):
    monkeypatch.setattr(auth, "load_users", lambda: dict(USERS))


@pytest.mark.parametrize("username, expected", [
    ("admin1", "admin"),
    ("demoted1", "denied"),       # criterion 18
    ("norole1", "denied"),        # criterion 18, entry with no role field
    ("gone_admin", "unknown"),    # criterion 4
    ("broken1", "unknown"),
    ("", "unknown"),
    (None, "unknown"),
])
def test_access_comes_from_the_users_file(users, username, expected):
    assert admin._admin_access(username) == expected


@pytest.mark.parametrize("content", [None, "{ not json"])
def test_missing_or_invalid_users_file_denies_access(tmp_path, monkeypatch, content):
    # Criteria 7 and 22: the real load_users, no fake
    users_file = tmp_path / "users.json"
    if content is not None:
        users_file.write_text(content, encoding="utf-8")
    monkeypatch.setattr(auth, "USERS_FILE", users_file)
    assert admin._admin_access("admin1") == "unknown"


def test_valid_users_file_grants_access(tmp_path, monkeypatch):
    # Criteria 8 and 21 at the level of the users file
    users_file = tmp_path / "users.json"
    users_file.write_text('{"admin1": {"role": "ADMIN"}}', encoding="utf-8")
    monkeypatch.setattr(auth, "USERS_FILE", users_file)
    assert admin._admin_access("admin1") == "admin"


def test_stale_session_is_cleared_without_logging_the_name(monkeypatch):
    session = {"authenticated": True, "username": "gone_MARKER_7731", "role": "ADMIN"}
    targets, lines = [], []
    monkeypatch.setattr(admin, "app", SimpleNamespace(storage=SimpleNamespace(user=session)))
    monkeypatch.setattr(admin, "ui", SimpleNamespace(navigate=SimpleNamespace(to=targets.append)))
    monkeypatch.setattr(admin, "slog", SimpleNamespace(warning=lines.append))
    admin._end_stale_session()
    assert session == {}
    assert targets == ["/login"]
    assert lines and not any("MARKER_7731" in line for line in lines)


PAGE_SOURCE = inspect.getsource(admin.create_admin_page)


@pytest.mark.parametrize("handler", ["refresh_table", "delete_selected", "reingest_selected", "ingest_all"])
def test_every_action_checks_the_users_file_first(handler):
    # Criteria 6, 19, 20, 22: the guard is the first statement, before any change
    pattern = rf"async def {handler}\(\):\s*\n\s*if not still_admin\(\):\s*\n\s*return\n"
    assert re.search(pattern, PAGE_SOURCE), handler


def test_page_does_not_trust_the_cached_role():
    assert "get('role'" not in PAGE_SOURCE
    assert 'get("role"' not in PAGE_SOURCE
    assert "_admin_access(username)" in PAGE_SOURCE


def test_refusal_notifies_before_clearing_the_list():
    # Delete and Re-ingest live inside the list container: clearing it first deletes
    # the slot of the clicked button, and the notification or the redirect is lost
    # (seen in a real browser)
    guard = PAGE_SOURCE[PAGE_SOURCE.index("def still_admin"):PAGE_SOURCE.index("async def refresh_table")]
    clear = guard.index("doc_table_container.clear()")
    assert guard.index("_end_stale_session()") < clear
    assert guard.index("ui.notify(") < clear
