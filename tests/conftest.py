import os

import pytest

from pie_wiki.app import create_app

PASSWORD = "pw-for-tests"


@pytest.fixture
def app(tmp_path, monkeypatch):
    for var in ("PIE_SECRET_KEY", "PIE_CONFIG", "PIE_PASSWD_FILE",
                "PIE_ADMIN_USER", "PIE_ADMIN_PASSWORD"):
        monkeypatch.delenv(var, raising=False)
    app = create_app(str(tmp_path / "data"))
    app.config["TESTING"] = True
    users = app.extensions["pie_passwd"]
    users.add_user("root", PASSWORD, ["admin"])
    users.add_user("hr1", PASSWORD, ["hr"])
    users.add_user("eve", PASSWORD)
    # Sample pages for the tests (the shipped seed is just the front page).
    pages = app.extensions["pie_perms"].root
    write(pages, "main/index.md", "Main space")
    write(pages, "main/SomePage/index.md", "Some page")
    return app


@pytest.fixture
def pages(app):
    return app.extensions["pie_perms"].root


@pytest.fixture
def client_for(app):
    def make(username=None):
        client = app.test_client()
        if username:
            r = client.post("/_login", data={"username": username, "password": PASSWORD})
            assert r.status_code == 302, f"login failed for {username}"
        return client
    return make


def write(base, relpath, text):
    path = os.path.join(base, relpath)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
