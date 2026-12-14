import logging
import os
import secrets

from flask import Flask, redirect, url_for
from flask_login import LoginManager
from flask_themes2 import Themes

from funcs.login import User, login_bp
from funcs.page import page_bp

DEFAULT_SPACE = os.environ.get('PIE_DEFAULT_SPACE', 'main')
DEFAULT_PAGE = os.environ.get('PIE_DEFAULT_PAGE', 'Home')

app = Flask(__name__)

app.secret_key = os.environ.get('PIE_SECRET_KEY')
if not app.secret_key:
    app.secret_key = secrets.token_hex(32)
    logging.warning('PIE_SECRET_KEY is not set; using a random key. '
                    'Logins will not survive a restart.')

Themes(app, app_identifier='pie')

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login.login'


@login_manager.user_loader
def load_user(user_id):
    return User(user_id)


@app.route('/')
def index():
    return redirect(url_for('page.render_markdown', space=DEFAULT_SPACE, page=DEFAULT_PAGE))


app.register_blueprint(login_bp)
app.register_blueprint(page_bp)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=os.environ.get('FLASK_DEBUG') == '1')
