FROM ghcr.io/astral-sh/uv:0.13.9 AS uv

FROM python:3.15-slim

ENV TZ=Asia/Tokyo

WORKDIR /app

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        iputils-ping \
        curl \
        tzdata && \
    ln -snf /usr/share/zoneinfo/Asia/Tokyo /etc/localtime && \
    echo 'Asia/Tokyo' > /etc/timezone && \
    rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-python-downloads --no-cache

COPY homeiot/ ./homeiot/
COPY ca/ ./ca/

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app

CMD ["python", "-m", "homeiot.cli", "web"]
