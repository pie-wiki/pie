from pie_wiki.app import create_app


def make_app(tmp_path, monkeypatch, **env):
    for var in ("PIE_SECRET_KEY", "PIE_CONFIG", "PIE_PASSWD_FILE",
                "PIE_ADMIN_USER", "PIE_ADMIN_PASSWORD"):
        monkeypatch.delenv(var, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return create_app(str(tmp_path / "data"))


def login(app, username, password):
    return app.test_client().post("/_login", data={"username": username, "password": password})


def test_admin_from_env(tmp_path, monkeypatch):
    app = make_app(tmp_path, monkeypatch, PIE_ADMIN_USER="boss", PIE_ADMIN_PASSWORD="s3cret")
    assert login(app, "boss", "s3cret").status_code == 302
    entry = app.extensions["pie_passwd"].list_users()[0]
    assert entry.username == "boss" and entry.groups == {"admin"}


def test_admin_env_does_not_reset_password(tmp_path, monkeypatch):
    app = make_app(tmp_path, monkeypatch, PIE_ADMIN_PASSWORD="first")
    app.extensions["pie_passwd"].set_password("admin", "changed")
    app = make_app(tmp_path, monkeypatch, PIE_ADMIN_PASSWORD="first")
    assert login(app, "admin", "changed").status_code == 302
    assert login(app, "admin", "first").status_code == 200  # rejected


def test_no_users_hint(tmp_path, monkeypatch):
    app = make_app(tmp_path, monkeypatch)
    assert app.extensions["pie_passwd"].list_users() == []
    assert b"no accounts yet" in app.test_client().get("/_login").data
    app.extensions["pie_passwd"].add_user("a", "pw")
    assert b"no accounts yet" not in app.test_client().get("/_login").data
