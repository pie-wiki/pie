"""`pie-wiki` command (also `python -m pie_wiki`).

    pie-wiki run --debug          development server
    pie-wiki user add alice -g admin
    pie-wiki user list

Production serving goes through gunicorn: gunicorn 'pie_wiki.app:create_app()'
"""
from flask.cli import FlaskGroup

from .app import create_app


def main():
    FlaskGroup(create_app=create_app, help=__doc__)()


if __name__ == '__main__':
    main()
