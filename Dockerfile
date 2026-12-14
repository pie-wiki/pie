# syntax=docker/dockerfile:1

# --- build: make the wheel ----------------------------------------------------
FROM python:3.13-slim AS build
# The package version normally comes from git tags; .git isn't in the build
# context, so CI passes the version in. Local builds get 0.0.0+local.
ARG VERSION=0.0.0+local
ENV SETUPTOOLS_SCM_PRETEND_VERSION=${VERSION}
WORKDIR /src
RUN pip install --no-cache-dir build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m build --wheel --outdir /dist

# --- runtime -------------------------------------------------------------------
FROM python:3.13-slim
ARG VERSION=0.0.0+local
LABEL org.opencontainers.image.title="pie-wiki" \
      org.opencontainers.image.source="https://github.com/pie-wiki/pie" \
      org.opencontainers.image.version="${VERSION}"

ENV PYTHONDONTWRITEBYTECODE=1 \
    HOME=/home/pie \
    PYTHONUNBUFFERED=1 \
    PIE_DATA_DIR=/data

COPY --from=build /dist/*.whl /tmp/
# /home/pie is writable by any UID (gunicorn keeps its control socket in
# $HOME), so `docker run -u` and compose `user:` work.
RUN pip install --no-cache-dir "$(ls /tmp/*.whl)[server]" && rm /tmp/*.whl \
 && useradd --system --uid 10001 --create-home --home-dir /home/pie pie \
 && mkdir /data && chown pie /data \
 && chmod 1777 /home/pie

USER 10001
WORKDIR /data
VOLUME /data
EXPOSE 8000

# Threads, not processes: the passwd/perms caches are per process, and one
# process keeps memory low. Scale with replicas only if /data is shared (RWX).
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", \
     "--access-logfile", "-", "pie_wiki.app:create_app()"]
