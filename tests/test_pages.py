import os

from conftest import write


def test_seeded_home_page(client_for):
    r = client_for().get("/")
    assert r.status_code == 200
    assert b"Welcome to Pie Wiki" in r.data
    assert b">main<" in r.data  # subpages are listed


def test_title_not_repeated(client_for, pages):
    # The page's own "# Heading" is the title; the template adds none.
    html = client_for().get("/").get_data(as_text=True)
    assert html.count("<h1") == 1
    # A page with no heading of its own gets its name as the title.
    write(pages, "main/Plain/index.md", "just text")
    html = client_for().get("/main/Plain").get_data(as_text=True)
    assert html.count("<h1") == 1 and "<h1>Plain</h1>" in html


def test_health(client_for):
    assert client_for().get("/_health").data == b"ok"


def test_create_nested_and_edit(client_for, pages):
    client = client_for("eve")
    r = client.post("/main/_new", data={"title": "Deep Page", "content": "a\r\nb"})
    assert r.headers["Location"] == "/main/Deep%20Page"
    client.post("/main/Deep Page/_new", data={"title": "Deeper", "content": "z"})
    assert client.get("/main/Deep%20Page/Deeper").status_code == 200
    with open(os.path.join(pages, "main", "Deep Page", "index.md")) as f:
        assert f.read() == "a\nb"
    client.post("/main/Deep Page/_edit", data={"content": "edited"})
    assert b"edited" in client.get("/main/Deep%20Page").data


def test_title_validation(client_for):
    client = client_for("eve")
    client.post("/main/_new", data={"title": "Dup"})
    assert b"already exists" in client.post("/main/_new", data={"title": "Dup"}).data
    for bad in ("_x", ".x", "..", "a/b", "a\\b", "a\x00b"):
        assert b"Invalid title" in client.post("/main/_new", data={"title": bad}).data


def test_missing_page_offers_create(client_for):
    r = client_for("eve").get("/main/Nope")
    assert r.status_code == 404 and b"Create it" in r.data
    assert b"Create it" not in client_for().get("/main/Nope").data


def test_path_traversal(client_for):
    client = client_for()
    for url in ("/main/..%2F..%2Fpasswd", "/main/%2e%2e/%2e%2e/passwd", "/_hidden",
                "/main/.git", "/main/SomePage/index.md"):
        assert client.get(url).status_code == 404, url


def test_attachments(client_for, pages):
    write(pages, "main/SomePage/pic.png", "\x89PNG")
    write(pages, "main/SomePage/evil.svg", "<svg><script>alert(1)</script></svg>")
    client = client_for()
    r = client.get("/main/SomePage/pic.png")
    assert r.status_code == 200 and "sandbox" in r.headers["Content-Security-Policy"]
    r = client.get("/main/SomePage/evil.svg")
    assert r.headers["Content-Disposition"] == "attachment"
