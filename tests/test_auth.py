from pie_wiki.auth.passwd import PasswdFileBackend


def test_passwd_round_trip(tmp_path):
    backend = PasswdFileBackend(str(tmp_path / "passwd"))
    backend.add_user("alice", "s3cret", ["admin", "editors"])
    assert backend.authenticate("alice", "s3cret").groups == {"admin", "editors"}
    assert backend.authenticate("alice", "wrong") is None
    assert backend.authenticate("nobody", "s3cret") is None
    assert "s3cret" not in (tmp_path / "passwd").read_text()
    assert (tmp_path / "passwd").stat().st_mode & 0o777 == 0o600


def test_disable_and_delete(tmp_path):
    backend = PasswdFileBackend(str(tmp_path / "passwd"))
    backend.add_user("bob", "pw")
    backend.set_disabled("bob", True)
    assert backend.authenticate("bob", "pw") is None
    assert backend.get_user("bob") is None
    backend.set_disabled("bob", False)
    assert backend.authenticate("bob", "pw") is not None
    backend.delete_user("bob")
    assert backend.get_user("bob") is None


def test_malformed_line_is_skipped(tmp_path):
    path = tmp_path / "passwd"
    backend = PasswdFileBackend(str(path))
    backend.add_user("alice", "pw")
    with open(path, "a") as f:
        f.write("garbage\n")
    assert backend.authenticate("alice", "pw") is not None


def test_login_logout_and_safe_next(client_for):
    client = client_for()
    r = client.post("/_login?next=https://evil.example",
                    data={"username": "eve", "password": "pw-for-tests"})
    assert r.headers["Location"] == "/"
    r = client.get("/_logout")
    assert client.get("/main/_new").status_code == 302


def test_bad_credentials(client_for):
    r = client_for().post("/_login", data={"username": "eve", "password": "nope"})
    assert b"Invalid credentials" in r.data


def test_disabling_user_ends_session(app, client_for):
    client = client_for("eve")
    assert client.get("/main/_new").status_code == 200
    app.extensions["pie_passwd"].set_disabled("eve", True)
    assert client.get("/main/_new").status_code == 302
