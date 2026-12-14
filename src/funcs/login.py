import logging
import os

from flask import Blueprint, redirect, request, session, url_for
from flask_login import UserMixin, login_user, logout_user
from flask_themes2 import get_theme, render_theme_template

login_bp = Blueprint('login', __name__)

ADMIN_USER = os.environ.get('PIE_ADMIN_USER', 'admin')
ADMIN_PASSWORD = os.environ.get('PIE_ADMIN_PASSWORD', 'admin')
if ADMIN_PASSWORD == 'admin':
    logging.warning('The admin password is the default "admin". '
                    'Set PIE_ADMIN_USER and PIE_ADMIN_PASSWORD before exposing this wiki.')

users = {ADMIN_USER: ADMIN_PASSWORD}


class User(UserMixin):
    def __init__(self, id):
        self.id = id


def get_current_theme():
    return get_theme('default')


def _safe_next(target):
    # Only follow relative paths on this site.
    if target and target.startswith('/') and not target.startswith('//'):
        return target
    return url_for('index')


@login_bp.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        if username in users and users[username] == password:
            login_user(User(username))
            session['username'] = username
            return redirect(_safe_next(request.args.get('next')))
        error = 'Invalid credentials. Please try again.'
    return render_theme_template(get_current_theme(), 'login.html', error=error)


@login_bp.route('/logout')
def logout():
    logout_user()
    session.pop('username', None)
    return redirect(url_for('index'))
