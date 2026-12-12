"""Markdown -> safe HTML.

Rendering is a pipeline: Markdown (plus any extensions: wiki links and the
like, later supplied by plugins) produces HTML, then that HTML is *always*
sanitised with an allowlist before it reaches a browser. Sanitising runs last
so nothing an extension emits, or an editor writes as raw HTML in a page, can
get script into the page.

What survives: ordinary formatting, headings, lists, tables, code, links and
images. What is removed: <script>, <style>, <iframe>, <form>/<input>, event
handlers (onclick=...), style= attributes, and javascript:/data: URLs. Links
get rel="noopener noreferrer".
"""
import markdown
import nh3

# nh3's defaults are a sensible allowlist; add only what Markdown itself emits
# that they leave out. Widen this deliberately (e.g. 'class' on <code> for
# syntax highlighting), never by turning sanitising off.
ALLOWED_TAGS = set(nh3.ALLOWED_TAGS)
ALLOWED_ATTRIBUTES = {tag: set(attrs) for tag, attrs in nh3.ALLOWED_ATTRIBUTES.items()}
ALLOWED_ATTRIBUTES.setdefault('a', set()).add('title')
ALLOWED_ATTRIBUTES.setdefault('img', set()).add('title')
ALLOWED_ATTRIBUTES.setdefault('abbr', set()).add('title')

URL_SCHEMES = {'http', 'https', 'mailto'}  # relative URLs are always allowed

MARKDOWN_EXTENSIONS = ['tables', 'fenced_code', 'sane_lists']


def sanitize(html):
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES,
                     url_schemes=URL_SCHEMES)


def render_markdown(text, extensions=()):
    html = markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS + list(extensions))
    return sanitize(html)
