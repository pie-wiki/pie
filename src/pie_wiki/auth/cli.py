"""`pie-wiki user ...` commands for managing the local passwd file."""
import click
from flask import current_app
from flask.cli import AppGroup

user_cli = AppGroup("user", help="Manage local (passwd file) users.")


def _local():
    return current_app.extensions["pie_passwd"]


def _run(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError) as e:
        raise click.ClickException(e.args[0])


def _groups(value):
    return [g.strip() for g in value.split(",") if g.strip()] if value else []


@user_cli.command("add")
@click.argument("username")
@click.option("--groups", "-g", default="", help="Comma-separated groups, e.g. admin,editors")
@click.password_option()
def add(username, groups, password):
    _run(_local().add_user, username, password, _groups(groups))
    click.echo(f"Added user {username}.")


@user_cli.command("passwd")
@click.argument("username")
@click.password_option()
def passwd(username, password):
    _run(_local().set_password, username, password)
    click.echo(f"Password changed for {username}.")


@user_cli.command("groups")
@click.argument("username")
@click.argument("groups")
def groups(username, groups):
    """Replace USERNAME's groups with GROUPS (comma-separated, '' for none)."""
    _run(_local().set_groups, username, _groups(groups))
    click.echo(f"Groups updated for {username}.")


@user_cli.command("disable")
@click.argument("username")
def disable(username):
    _run(_local().set_disabled, username, True)
    click.echo(f"Disabled {username}; existing sessions end on their next request.")


@user_cli.command("enable")
@click.argument("username")
def enable(username):
    _run(_local().set_disabled, username, False)
    click.echo(f"Enabled {username}.")


@user_cli.command("del")
@click.argument("username")
@click.confirmation_option(prompt="Delete this user?")
def delete(username):
    _run(_local().delete_user, username)
    click.echo(f"Deleted {username}.")


@user_cli.command("list")
def list_users():
    for e in _local().list_users():
        flags = " (disabled)" if e.disabled else ""
        click.echo(f"{e.username}{flags}\t{','.join(sorted(e.groups))}")
