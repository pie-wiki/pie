"""Application factory.

All state lives in one data directory ($PIE_DATA_DIR, default ./data):

    data/
      config.yaml   site settings (seeded from the package on first run)
      pages/        the wiki (seeded with sample pages on first run)
      passwd        local users (`pie-wiki user add ...`)
      secret_key    session signing key (generated on first run)

so a container needs exactly one volume, mounted at the data directory.
"""
import logging
import os
import secrets
import shutil

from flask import Flask
from flask_login import LoginManager, current_user
import flask_themes2

from . import auth, settings
from .auth.cli import user_cli
from .auth.passwd import PasswdFileBackend
from .auth.perms import Permissions
from .funcs.login import login_bp
from .funcs.page import page_bp

SEED_DIR = os.path.join(os.path.dirname(__file__), 'seed')

log = logging.getLogger(__name__)

# Defence in depth behind the HTML sanitiser: no inline or third-party script
# may run, even if something got past it. Images may come from https sites so
# pages can embed external pictures.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; object-src 'none'; "
    "img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'self'"
)


_themes_rule_added = False


def init_themes(app):
    """What flask_themes2.Themes(app) does, minus a bug: it adds its URL rule
    to a module-level blueprint on every call, which Flask rejects once that
    blueprint is registered, so a second app in one process (tests) fails."""
    global _themes_rule_added
    flask_themes2.ThemeManager(app, 'pie_wiki')
    app.jinja_env.globals.update(
        theme=flask_themes2.global_theme_template,
        theme_static=flask_themes2.global_theme_static,
        theme_get_info=flask_themes2.global_theme_get_info,
    )
    blueprint = flask_themes2.themes_blueprint
    if not _themes_rule_added:
        blueprint.url_prefix = '/_themes'
        blueprint.add_url_rule('/<themeid>/<path:filename>', 'static',
                               view_func=flask_themes2.static)
        _themes_rule_added = True
    app.register_blueprint(blueprint)


def data_dir():
    return os.path.abspath(os.environ.get('PIE_DATA_DIR', 'data'))


def seed_data_dir(path):
    """Give an empty data directory a config file and starter pages."""
    os.makedirs(path, exist_ok=True)
    config = os.path.join(path, 'config.yaml')
    if not os.path.exists(config):
        shutil.copyfile(os.path.join(SEED_DIR, 'config.yaml'), config)
    pages = os.path.join(path, 'pages')
    if not os.path.exists(pages):
        shutil.copytree(os.path.join(SEED_DIR, 'pages'), pages)


def load_secret_key(path):
    """PIE_SECRET_KEY from the environment, else a random key generated once
    and kept in the data dir so sessions survive restarts."""
    if os.environ.get('PIE_SECRET_KEY'):
        return os.environ['PIE_SECRET_KEY']
    key_file = os.path.join(path, 'secret_key')
    try:
        with open(key_file) as f:
            return f.read().strip()
    except FileNotFoundError:
        key = secrets.token_hex(32)
        fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(key)
        return key


def bootstrap_admin(passwd_backend):
    """Create the first admin from $PIE_ADMIN_USER / $PIE_ADMIN_PASSWORD, so a
    new wiki can be logged into without running the CLI. An existing user of
    that name is left alone: change passwords with `pie-wiki user passwd`."""
    password = os.environ.get('PIE_ADMIN_PASSWORD')
    if not password:
        return
    username = os.environ.get('PIE_ADMIN_USER') or 'admin'
    if passwd_backend.get_user(username) is not None:
        return
    try:
        passwd_backend.add_user(username, password, ['admin'])
    except ValueError as e:  # bad name, or another process just created it
        if passwd_backend.get_user(username) is None:
            raise ValueError(f'PIE_ADMIN_USER: {e}') from e
    else:
        log.warning('Created admin user %r from PIE_ADMIN_PASSWORD.', username)


def create_app(data_path=None):
    data_path = os.path.abspath(data_path or data_dir())
    seed_data_dir(data_path)

    # '_' prefixed URLs are reserved for the system; pages own everything else.
    app = Flask(__name__, static_url_path='/_static')
    app.secret_key = load_secret_key(data_path)
    app.config['PIE'] = pie_config = settings.load(os.environ.get(
        'PIE_CONFIG', os.path.join(data_path, 'config.yaml')))
    app.config.update(
        PIE_DATA_DIR=data_path,
        PASSWD_FILE=os.environ.get('PIE_PASSWD_FILE', os.path.join(data_path, 'passwd')),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE='Lax',
    )
    init_themes(app)

    # Login: the local passwd file is the first backend; plugins can register
    # more with auth.register_backend(...), tried in order after it.
    passwd_backend = PasswdFileBackend(app.config['PASSWD_FILE'])
    auth.register_backend(passwd_backend, app)
    app.extensions['pie_passwd'] = passwd_backend
    bootstrap_admin(passwd_backend)
    app.cli.add_command(user_cli)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login.login'
    login_manager.user_loader(auth.load_user)

    # Permissions: page perms.yaml files, nearest first, then config.yaml.
    pages_dir = os.path.join(data_path, pie_config['pages_dir'])
    app.extensions['pie_perms'] = permissions = Permissions(
        pages_dir, pie_config['permissions'], pie_config['superusers'])

    @app.context_processor
    def pie_template_globals():
        def can(action, path=''):
            parts = [p for p in path.split('/') if p]
            return permissions.allowed(current_user, action, parts)
        return {'can': can, 'site_name': pie_config['site_name']}

    @app.after_request
    def security_headers(response):
        response.headers.setdefault('Content-Security-Policy', CONTENT_SECURITY_POLICY)
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        return response

    @app.route('/_health')
    def health():
        """Liveness/readiness probe: the app is up and can see its pages."""
        if not os.path.isdir(permissions.root):
            return 'pages directory missing', 503
        return 'ok'

    app.register_blueprint(login_bp)
    app.register_blueprint(page_bp)
    return app
