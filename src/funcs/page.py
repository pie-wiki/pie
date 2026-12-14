import os
import re

import markdown
from flask import Blueprint, abort, redirect, request, url_for
from flask_login import login_required
from flask_themes2 import get_theme, render_theme_template

page_bp = Blueprint('page', __name__)

PAGES_DIR = os.environ.get(
    'PIE_PAGES_DIR',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pages'),
)

# Space and page names become file and folder names, so keep them simple.
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]*$')
MD_EXTENSIONS = ['extra', 'toc', 'sane_lists']


def get_current_theme():
    return get_theme('default')


def _check_name(name):
    if not NAME_RE.match(name or ''):
        abort(404)
    return name


def _page_path(space, page):
    return os.path.join(PAGES_DIR, _check_name(space), f'{_check_name(page)}.md')


@page_bp.route('/<space>/<page>')
def render_markdown(space, page):
    md_path = _page_path(space, page)
    if not os.path.exists(md_path):
        abort(404)
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    html_content = markdown.markdown(content, extensions=MD_EXTENSIONS)
    return render_theme_template(get_current_theme(), 'page.html',
                                 content=html_content, space=space, page=page)


@page_bp.route('/<space>/<page>/edit', methods=['GET', 'POST'])
@login_required
def edit_page(space, page):
    md_path = _page_path(space, page)
    if request.method == 'POST':
        content = request.form.get('content', '')
        os.makedirs(os.path.dirname(md_path), exist_ok=True)
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return redirect(url_for('page.render_markdown', space=space, page=page))
    content = ''
    if os.path.exists(md_path):
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
    return render_theme_template(get_current_theme(), 'edit_page.html',
                                 content=content, space=space, page=page)


@page_bp.route('/<space>/new', methods=['GET', 'POST'])
@login_required
def create_page(space):
    _check_name(space)
    if request.method == 'POST':
        page_name = request.form.get('page_name', '').strip()
        content = request.form.get('content', '')

        def form_error(msg):
            return render_theme_template(get_current_theme(), 'create_page.html',
                                         error=msg, space=space,
                                         page_name=page_name, content=content)

        if not page_name:
            return form_error('Page name is required.')
        if not NAME_RE.match(page_name):
            return form_error('Use only letters, numbers, "-" and "_" in page names.')
        md_path = _page_path(space, page_name)
        if page_name == 'new' or os.path.exists(md_path):
            return form_error('Page already exists.')
        os.makedirs(os.path.dirname(md_path), exist_ok=True)
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return redirect(url_for('page.render_markdown', space=space, page=page_name))
    return render_theme_template(get_current_theme(), 'create_page.html', space=space)
