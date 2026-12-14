"""Wiki pages.

A page is a folder under the pages root; its content is ``index.md`` and any
other files in the folder (images, attachments) are served alongside it.
Subpages are subfolders, nested as deep as you like:

    pages/Engineering/Onboarding/index.md   ->  /Engineering/Onboarding
    pages/Engineering/Onboarding/diagram.png ->  /Engineering/Onboarding/diagram.png

Path segments starting with '_' or '.' are reserved: '_' for system routes
(/_login, /<page>/_edit, /<page>/_new, /_themes) and '.' for hidden files.
"""
import os
import tempfile
import unicodedata

from flask import (Blueprint, abort, current_app, redirect, request,
                   send_from_directory, url_for)
from flask_login import current_user
from flask_themes2 import get_theme, render_theme_template

from ..auth.perms import PERMS_FILE
from .markup import render_markdown

page_bp = Blueprint('page', __name__)

INDEX_FILE = 'index.md'
HIDDEN_FILES = {INDEX_FILE, PERMS_FILE}
MAX_SEGMENT = 200

ATTACHMENT_CSP = "default-src 'none'; img-src 'self'; media-src 'self'; sandbox"
# Shown in the browser; everything else (html, svg, xml, js, ...) downloads.
INLINE_MIMETYPES = {
    'image/png', 'image/jpeg', 'image/gif', 'image/webp', 'image/avif',
    'application/pdf', 'text/plain', 'audio/mpeg', 'audio/ogg', 'video/mp4',
    'video/webm',
}


def perms():
    return current_app.extensions['pie_perms']


def render(template, **kwargs):
    theme = get_theme(current_app.config['PIE']['theme'])
    return render_theme_template(theme, template, **kwargs)


# --- paths -------------------------------------------------------------------

def valid_segment(name):
    return (bool(name) and len(name) <= MAX_SEGMENT and name == name.strip()
            and name[0] not in '._' and '/' not in name and '\\' not in name
            and not any(unicodedata.category(c).startswith('C') for c in name))


def split_path(path):
    """URL path -> list of validated segments; 404 on anything invalid."""
    parts = [p for p in path.split('/') if p]
    if not all(valid_segment(p) for p in parts):
        abort(404)
    return parts


def fs_path(parts):
    """Filesystem path for ``parts``, guaranteed inside the pages root even
    if someone has put a symlink in there."""
    root = perms().root
    path = os.path.join(root, *parts)
    real = os.path.realpath(path)
    if real != root and not real.startswith(root + os.sep):
        abort(404)
    return path


def join(parts):
    return '/'.join(parts)


def require(action, parts):
    if perms().allowed(current_user, action, parts):
        return
    if not current_user.is_authenticated:
        abort(current_app.login_manager.unauthorized())
    abort(403)


def write_atomic(path, text):
    directory = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix='.tmp.')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def read_text(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return ''


def clean_content(text):
    return text.replace('\r\n', '\n')


# --- page info for templates -------------------------------------------------

def breadcrumbs(parts):
    return [(parts[i], join(parts[:i + 1])) for i in range(len(parts))]


def children(parts):
    directory = fs_path(parts)
    names = []
    with os.scandir(directory) as it:
        for entry in it:
            if (entry.is_dir() and valid_segment(entry.name)
                    and perms().allowed(current_user, 'read', parts + [entry.name])):
                names.append(entry.name)
    names.sort(key=str.casefold)
    return [(name, join(parts + [name])) for name in names]


def title_of(parts):
    return parts[-1] if parts else current_app.config['PIE']['site_name']


# --- routes ------------------------------------------------------------------

@page_bp.route('/', defaults={'path': ''})
@page_bp.route('/<path:path>')
def view(path):
    parts = split_path(path)
    target = fs_path(parts)

    # A file inside a page folder: an image or attachment of that page.
    if os.path.isfile(target):
        if parts[-1] in HIDDEN_FILES:
            abort(404)
        require('read', parts[:-1])
        response = send_from_directory(os.path.dirname(target), parts[-1])
        # Attachments are user content: never let one run as a page on this
        # site (an .html or .svg file can carry script). Sandbox it, and make
        # anything that a browser would render as a document download instead.
        response.headers['Content-Security-Policy'] = ATTACHMENT_CSP
        if response.mimetype not in INLINE_MIMETYPES:
            response.headers['Content-Disposition'] = 'attachment'
        return response

    require('read', parts)
    if not os.path.isdir(target):
        parent = parts[:-1]
        can_create = bool(parts) and os.path.isdir(fs_path(parent)) \
            and perms().allowed(current_user, 'create', parent)
        return render('page.html', exists=False, title=title_of(parts),
                      path=path, parent=join(parent), crumbs=breadcrumbs(parts),
                      can_create=can_create), 404

    source = read_text(os.path.join(target, INDEX_FILE))
    return render('page.html', exists=True, title=title_of(parts), path=join(parts),
                  content=render_markdown(source), crumbs=breadcrumbs(parts),
                  children=children(parts))


@page_bp.route('/_edit', defaults={'path': ''}, methods=['GET', 'POST'])
@page_bp.route('/<path:path>/_edit', methods=['GET', 'POST'])
def edit(path):
    parts = split_path(path)
    require('edit', parts)
    target = fs_path(parts)
    if not os.path.isdir(target):
        abort(404)
    index = os.path.join(target, INDEX_FILE)
    if request.method == 'POST':
        write_atomic(index, clean_content(request.form.get('content', '')))
        return redirect(url_for('page.view', path=join(parts)))
    return render('edit_page.html', title=title_of(parts), path=join(parts),
                  crumbs=breadcrumbs(parts), content=read_text(index))


@page_bp.route('/_new', defaults={'path': ''}, methods=['GET', 'POST'])
@page_bp.route('/<path:path>/_new', methods=['GET', 'POST'])
def new(path):
    """Create a subpage of ``path``. Needs 'create' on the parent."""
    parent = split_path(path)
    require('create', parent)
    if not os.path.isdir(fs_path(parent)):
        abort(404)

    title = request.values.get('title', '').strip()
    content = request.form.get('content', '')
    error = None
    if request.method == 'POST':
        if not valid_segment(title):
            error = "Invalid title: it can't be empty, start with '_' or '.', or contain '/' or '\\'."
        else:
            target = fs_path(parent + [title])
            try:
                os.mkdir(target)
            except FileExistsError:
                error = 'A page with that title already exists.'
            else:
                write_atomic(os.path.join(target, INDEX_FILE), clean_content(content))
                return redirect(url_for('page.view', path=join(parent + [title])))
    return render('create_page.html', path=join(parent), crumbs=breadcrumbs(parent),
                  title=title, content=content, error=error)
