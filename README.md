# Pie Wiki

A small, self-hosted wiki built with [Flask](https://flask.palletsprojects.com/). Pages are plain Markdown files on disk, grouped into *spaces*, so your content stays easy to read, back up and keep in git.

- Markdown pages, rendered with [Python-Markdown](https://python-markdown.github.io/) (tables, fenced code, footnotes, …)
- Spaces: each space is a folder of pages, served at `/<space>/<page>`
- Edit and create pages in the browser after logging in
- Themeable with [Flask-Themes2](https://github.com/sysr-q/flask-themes2)

A starter page, `main/Home`, ships with the wiki and is what the front page opens.

## Quick start (Docker)

You need [Docker](https://docs.docker.com/get-docker/) with Compose.

1. Clone the repository:

   ```sh
   git clone https://github.com/pie-wiki/pie.git
   cd pie
   ```

2. Create a `.env` file next to `docker-compose.yml` with your own login and a secret key:

   ```sh
   PIE_ADMIN_USER=admin
   PIE_ADMIN_PASSWORD=choose-a-strong-password
   PIE_SECRET_KEY=paste-a-long-random-string-here
   ```

   You can generate a secret key with `python3 -c "import secrets; print(secrets.token_hex(32))"`.

3. Start the wiki:

   ```sh
   docker compose up -d --build
   ```

4. Open <http://localhost:5000>, click **Log in**, and start editing the Home page.

Pages are stored in `src/pages/` on the host (mounted into the container), so they survive rebuilds.

The container runs as an unprivileged user with UID 1000, which needs write access to `src/pages/`. If saving a page fails with a server error, and your own UID isn't 1000, give it access:

```sh
sudo chown -R 1000:1000 src/pages
```

## Running without Docker

You need Python 3.10 or later.

```sh
cd src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app run --debug
```

Then open <http://localhost:5000>. Without any settings, the login is `admin` / `admin`.

For a production server without Docker, use gunicorn from `src/`:

```sh
gunicorn --bind 0.0.0.0:5000 --workers 2 --preload app:app
```

## Configuration

All settings are environment variables.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PIE_ADMIN_USER` | `admin` | Username for logging in. |
| `PIE_ADMIN_PASSWORD` | `admin` | Password for logging in. **Change this** before the wiki is reachable by anyone else. |
| `PIE_SECRET_KEY` | random at startup | Signs login sessions. Set it, or everyone is logged out whenever the wiki restarts. |
| `PIE_PAGES_DIR` | `src/pages` | Folder that holds the spaces and pages. |
| `PIE_DEFAULT_SPACE` | `main` | Space the front page opens. |
| `PIE_DEFAULT_PAGE` | `Home` | Page the front page opens. |

## Using the wiki

- **View a page:** `/<space>/<page>`, for example `/main/Home`.
- **Edit a page:** log in, then use **Edit** on the page (or go to `/<space>/<page>/edit`).
- **New page:** use **New page**, or go to `/<space>/new`. Visiting `/<space>/new` for a space that doesn't exist yet creates that space with its first page.
- **Link pages:** use normal Markdown links, e.g. `[Setup notes](/main/SetupNotes)`.

Space and page names may contain letters, numbers, `-` and `_`. Each page is stored as `src/pages/<space>/<page>.md`, so you can also add or edit pages directly on disk.

## Project layout

```text
src/
  app.py                 Flask app and front-page route
  funcs/login.py         Log in / log out
  funcs/page.py          View, edit and create pages
  pages/                 Your content: one folder per space
  themes/default/        Templates and CSS for the default theme
Dockerfile
docker-compose.yml
```

## Security notes

- There is a single login, set through environment variables. Anyone who logs in can edit every page.
- Page Markdown is rendered as HTML, including any raw HTML it contains. Only give the login to people you trust.
- Put the wiki behind HTTPS (for example a reverse proxy such as Caddy or nginx) if it is reachable over the internet.

## Contributing

Issues and pull requests are welcome at <https://github.com/pie-wiki/pie>.

## License

Pie Wiki is released under the [MIT License](LICENSE).
