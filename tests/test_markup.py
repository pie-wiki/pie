from html.parser import HTMLParser

import pytest

from pie_wiki.funcs.markup import render_markdown

BAD_TAGS = {"script", "iframe", "form", "input", "svg", "math", "style", "object", "embed"}


class Audit(HTMLParser):
    """Collects anything in sanitised output that could run script."""

    def __init__(self):
        super().__init__()
        self.problems = []

    def handle_starttag(self, tag, attrs):
        if tag in BAD_TAGS:
            self.problems.append(f"<{tag}>")
        for name, value in attrs:
            if name.startswith("on") or name == "style":
                self.problems.append(f"{tag}[{name}]")
            if name in ("href", "src") and value and \
                    value.strip().lower().startswith(("javascript:", "data:")):
                self.problems.append(f"{tag}[{name}={value}]")


def problems(html):
    audit = Audit()
    audit.feed(html)
    return audit.problems


@pytest.mark.parametrize("source", [
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    '<a href="javascript:alert(1)">x</a>',
    '<a href="JaVaScRiPt:alert(1)">x</a>',
    "[x](javascript:alert(1))",
    '![x](x" onerror="alert(1))',
    '<iframe src="https://evil.example"></iframe>',
    "<svg><script>alert(1)</script></svg>",
    "<form><input name=password></form>",
    '<div style="position:fixed">x</div>',
    '<a href="data:text/html,<script>alert(1)</script>">x</a>',
    "<math><mtext><table><mglyph><style><img src=x onerror=alert(1)>",
])
def test_dangerous_html_removed(source):
    assert problems(render_markdown(source)) == []


def test_normal_markdown_kept():
    html = render_markdown(
        '**b** [l](https://example.com "t") ![p](pic.png)\n\n'
        "| a | b |\n|---|---|\n| 1 | 2 |\n\n```\n<b>hi</b>\n```\n")
    assert "<strong>b</strong>" in html
    assert 'href="https://example.com"' in html and 'title="t"' in html
    assert '<img alt="p" src="pic.png">' in html
    assert "<table>" in html
    assert "&lt;b&gt;hi&lt;/b&gt;" in html


def test_page_titles_escaped(client_for, pages):
    from conftest import write
    write(pages, "main/<script>x</script>/index.md", "")
    html = client_for().get("/main").get_data(as_text=True)
    assert "<script>x</script>" not in html
