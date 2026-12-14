from conftest import write


def setup_hr(pages):
    write(pages, "HR/perms.yaml", 'read: ["@hr"]\nedit: ["@hr"]\ncreate: ["@hr"]\n')
    write(pages, "HR/index.md", "# Salaries")
    write(pages, "HR/Public/perms.yaml", 'read: ["*"]\n')
    write(pages, "HR/Public/index.md", "Holiday policy")


def test_private_space(client_for, pages):
    setup_hr(pages)
    anon = client_for().get("/HR")
    assert anon.status_code == 302 and anon.headers["Location"].startswith("/_login")
    assert client_for("eve").get("/HR").status_code == 403
    assert client_for("hr1").get("/HR").status_code == 200
    assert client_for("root").get("/HR").status_code == 200  # superuser


def test_nearest_perms_wins_per_action(client_for, pages):
    setup_hr(pages)
    assert client_for().get("/HR/Public").status_code == 200       # read opened up
    assert client_for("eve").get("/HR/Public/_edit").status_code == 403  # edit inherited


def test_hidden_children_not_listed(client_for, pages):
    setup_hr(pages)
    assert b'href="/HR"' not in client_for("eve").get("/").data
    assert b'href="/HR"' in client_for("hr1").get("/").data


def test_deny_entry(client_for, pages):
    write(pages, "main/perms.yaml", 'edit: ["!eve", "@*"]\n')
    assert client_for("eve").get("/main/SomePage/_edit").status_code == 403
    assert client_for("hr1").get("/main/SomePage/_edit").status_code == 200


def test_broken_perms_file_fails_closed(client_for, pages):
    write(pages, "Broken/perms.yaml", 'eidt: ["*"]\n')
    write(pages, "Broken/index.md", "x")
    assert client_for().get("/Broken").status_code == 302
    assert client_for("eve").get("/Broken").status_code == 403
    assert client_for("root").get("/Broken").status_code == 200


def test_anonymous_cannot_create(client_for):
    r = client_for().post("/main/_new", data={"title": "X"})
    assert r.status_code == 302 and r.headers["Location"].startswith("/_login")
