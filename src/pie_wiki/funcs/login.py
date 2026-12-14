from urllib.parse import urlsplit

from flask import Blueprint, current_app, request, redirect, url_for
from flask_login import login_user, logout_user

from .. import auth
from .page import render

login_bp = Blueprint('login', __name__)


def _safe_next(target):
    """Only follow ?next= to a path on this site, never an external URL."""
    if not target:
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or not target.startswith('/') or target.startswith('//'):
        return None
    return target


@login_bp.route('/_login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        user = auth.authenticate(request.form.get('username', ''),
                                 request.form.get('password', ''))
        if user is not None:
            login_user(user, remember=bool(request.form.get('remember')))
            return redirect(_safe_next(request.args.get('next')) or url_for('page.view'))
        error = 'Invalid credentials. Please try again.'
    # On a new install with only the local user file, explain how to make
    # the first account instead of showing a login nobody can use.
    no_users = (len(auth.backends()) == 1
                and not current_app.extensions['pie_passwd'].list_users())
    return render('login.html', error=error, no_users=no_users)


@login_bp.route('/_logout')
def logout():
    logout_user()
    return redirect(url_for('login.login'))
