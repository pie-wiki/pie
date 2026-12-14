# Contributing

## Branches

```
feature/whatever ──PR──▶ dev ──PR (peer reviewed)──▶ master
```

- **master** is what's released. It only changes through a reviewed pull
  request from `dev`; CI rejects PRs into master from any other branch.
- **dev** is the integration branch. Branch off it for any change, and open
  your PR against it. Every merge to dev publishes a dev build.
- **Any other branch** (`feature/…`, `fix/…`, …) is yours: branch from `dev`,
  PR back into `dev`.

## Builds

| Event | Docker image (`ghcr.io/pie-wiki/pie`) | Python package |
|---|---|---|
| PR into dev/master | built and tested, not published | built, attached to the run |
| Merge to `dev` | `:dev`, `:dev-<sha>` | `dev-latest` pre-release on GitHub |
| Merge to `master` | `:latest`, `:sha-<sha>` | attached to the run |
| Tag `v1.2.3` on master | `:1.2.3`, `:1.2` | GitHub release `v1.2.3` |

Versions come from git tags: a tagged commit is `1.2.3`; anything after it is
`1.2.4.devN+g<sha>`.

To release: once a dev → master PR is merged, tag the merge commit on master:

```sh
git switch master && git pull
git tag -a v0.1.0 -m "v0.1.0" && git push origin v0.1.0
```

## Developing

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
pie-wiki user add admin -g admin     # data lives in ./data (PIE_DATA_DIR)
pie-wiki run --debug
pytest
```

Or with Docker: `docker compose up --build`, then
`docker compose run --rm pie pie-wiki user add admin -g admin`.
