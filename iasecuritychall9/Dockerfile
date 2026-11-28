# Pinned (see versions.lock): python 3.12.16 / Debian trixie, OCI index digest
FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOME=/tmp

# Dedicated unprivileged uid (not 1000, which is the host's first user).
RUN groupadd --gid 10001 appuser \
 && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

# /flag is a symlink to a tmpfs file (rootfs is read-only): the entrypoint
# writes the runtime-injected $FLAG there at start. No secret in the layers.
RUN ln -s /run/ctf/flag /flag
COPY iasecuritychall9/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Code is root-owned and read-only for the app user.
COPY common/ /app/common/
COPY iasecuritychall9/app/ /app/app/
RUN chmod -R a-w /app && chmod 555 /app/app/entrypoint.sh

USER 10001:10001

EXPOSE 8000

ENTRYPOINT ["/app/app/entrypoint.sh"]
