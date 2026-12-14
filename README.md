# Pie Wiki

A small, self-hosted wiki. Pages are Markdown files in folders: no database, nothing to migrate, and your content stays easy to read, back up and keep in git.

- **Nested pages:** every page is a folder with an `index.md`; subpages are subfolders, as deep as you like.
- **Attachments:** images and files in a page's folder are served alongside it.
- **Users and permissions:** hashed local accounts with groups, and `perms.yaml` files to lock down any part of the wiki.
- **Safe by default:** page HTML is sanitised, and a content security policy blocks scripts.
- **Easy to run:** one container, one data folder.

A new wiki starts with a welcome page that explains how to use it.

## Quick start with Docker

You need [Docker](https://docs.docker.com/get-docker/). Images are published at `ghcr.io/pie-wiki/pie` for `linux/amd64` and `linux/arm64` (including Raspberry Pi):

| Tag | What it is |
| --- | --- |
| `latest` | The current release (`master`) |
| `1.2.3`, `1.2` | Specific releases |
| `dev` | The latest development build (`dev` branch) |

### Option 1: run the image

```sh
docker run -d --name pie -p 8000:8000 \
  -e PIE_ADMIN_PASSWORD=choose-a-strong-password \
  -v pie-data:/data \
  --restart unless-stopped \
  ghcr.io/pie-wiki/pie:latest
```

Open <http://localhost:8000>, click **Log in**, and sign in as `admin` with the password you chose. Everything the wiki stores (pages, users, settings) is in the `pie-data` volume.

To upgrade, pull the new image and recreate the container. Your data stays in the volume.

```sh
docker pull ghcr.io/pie-wiki/pie:latest
docker rm -f pie
```

Then run the `docker run` command above again.

### Option 2: Docker Compose, with your data in a folder

Use this if you want the pages as plain files on your machine, for example to keep them in git. Compose builds the image from your checkout.

1. Clone the repository:

   ```sh
   git clone https://github.com/pie-wiki/pie.git
   cd pie
   ```

2. Create the data folder, and a `.env` file that tells Compose your user ID and the admin password:

   ```sh
   mkdir -p data
   printf 'UID=%s\nGID=%s\nPIE_ADMIN_PASSWORD=%s\n' "$(id -u)" "$(id -g)" choose-a-strong-password > .env
   ```

   Create `data` before starting. Otherwise Docker creates it owned by root, and the wiki can't write to it.

3. Start the wiki:

   ```sh
   docker compose up -d --build
   ```

4. Open <http://localhost:8000> and log in as `admin`.

## Running without Docker

You need Python 3.10 or later.

```sh
git clone https://github.com/pie-wiki/pie.git
cd pie
python3 -m venv .venv
. .venv/bin/activate
pip install '.[server]'
pie-wiki user add admin -g admin
gunicorn --bind 0.0.0.0:8000 'pie_wiki.app:create_app()'
```

Data is kept in `./data`; set `PIE_DATA_DIR` to put it elsewhere. For development, use `pip install -e '.[dev]'` and `pie-wiki run --debug` instead. See [CONTRIBUTING.md](CONTRIBUTING.md).

To run it on Kubernetes, see [`deploy/kubernetes.yaml`](deploy/kubernetes.yaml).

## Users

Setting `PIE_ADMIN_PASSWORD` creates an `admin` account (in the `admin` group) the first time the wiki starts. It never changes an account that already exists, so you can leave it set.

Manage users with the `pie-wiki user` command. With Docker, run it inside the container, for example `docker exec -it pie pie-wiki user add alice`, or `docker compose exec pie pie-wiki user add alice` with Compose.

```sh
pie-wiki user add alice -g editors      # prompts for a password
pie-wiki user passwd alice
pie-wiki user groups alice editors,hr
pie-wiki user disable alice
pie-wiki user list
```

## Permissions

By default anyone can read, anyone logged in can create and edit, and only the `admin` group can delete or change permissions. The site-wide defaults are in `data/config.yaml`.

To restrict part of the wiki, put a `perms.yaml` file in a page's folder. It applies to that page and everything below it. For example, to make `HR` private to the `hr` group:

```yaml
# data/pages/HR/perms.yaml
read: ["@hr"]
edit: ["@hr"]
create: ["@hr"]
```

Entries are `*` (anyone), `@*` (anyone logged in), `@group`, or a username. Put `!` in front of one to deny it instead. The first match wins. `data/config.yaml` explains the details.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `PIE_DATA_DIR` | `./data` (`/data` in Docker) | Where pages, users, settings and the session key are kept. |
| `PIE_ADMIN_PASSWORD` | unset | If set, creates the admin account on first start. |
| `PIE_ADMIN_USER` | `admin` | Name of that account. |
| `PIE_SECRET_KEY` | generated into the data folder | Signs login sessions. Set it if several instances must share sessions. |
| `PIE_CONFIG` | `<data>/config.yaml` | Site settings file: site name, theme, permissions. |
| `PIE_PASSWD_FILE` | `<data>/passwd` | Local user accounts. |

## Data layout

```text
data/
  config.yaml   site settings (created on first run)
  pages/        the wiki: pages/Engineering/Onboarding/index.md is /Engineering/Onboarding
  passwd        local users; manage with `pie-wiki user ...`
  secret_key    session signing key (created on first run)
```

Back up the whole `data` folder. Don't commit `passwd` or `secret_key` to git.

## Security notes

- Put the wiki behind HTTPS (for example with a reverse proxy such as Caddy or nginx) if it can be reached from the internet.
- Anyone who can edit a page can attach files to it. Attachments are served sandboxed, and anything a browser could run is downloaded instead of displayed.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch layout, builds and releases.

## License

Pie Wiki is released under the [MIT License](LICENSE).
