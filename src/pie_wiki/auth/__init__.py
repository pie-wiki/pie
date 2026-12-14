"""Pluggable authentication for Pie.

Auth is a chain of backends. On login, each backend is asked in turn to
authenticate the credentials; the first one that returns a User wins.
The built-in backend is a flat passwd file (see passwd.py). Plugins can add
backends (LDAP, OAuth, PAM, ...) with ``register_backend``.
"""
from flask import current_app
from flask_login import UserMixin


class User(UserMixin):
    """A logged-in user. ``id`` is "<backend>:<username>" so that users with
    the same name in different backends never collide in the session."""

    def __init__(self, username, backend, groups=()):
        self.username = username
        self.backend = backend
        self.groups = frozenset(groups)
        self.id = f"{backend}:{username}"

    def in_group(self, group):
        return group in self.groups


class AuthBackend:
    """Base class for auth backends. Subclass and register to add a source."""

    name = "base"

    def authenticate(self, username, password):
        """Return a User if the credentials are valid, else None."""
        raise NotImplementedError

    def get_user(self, username):
        """Return a User for an existing session, or None if the user is gone
        (deleted or disabled), which logs them out."""
        raise NotImplementedError


def _backends(app=None):
    app = app or current_app
    return app.extensions.setdefault("pie_auth_backends", [])


def register_backend(backend, app=None):
    """Add a backend to the end of the app's chain. Intended for plugins."""
    chain = _backends(app)
    if any(b.name == backend.name for b in chain):
        raise ValueError(f"auth backend {backend.name!r} already registered")
    chain.append(backend)


def backends():
    return list(_backends())


def get_backend(name):
    return next((b for b in _backends() if b.name == name), None)


def authenticate(username, password):
    if not username or not password:
        return None
    for backend in _backends():
        user = backend.authenticate(username, password)
        if user is not None:
            return user
    return None


def load_user(user_id):
    """flask_login user_loader: resolve a session id back to a User."""
    backend_name, sep, username = user_id.partition(":")
    backend = get_backend(backend_name) if sep else None
    return backend.get_user(username) if backend else None
