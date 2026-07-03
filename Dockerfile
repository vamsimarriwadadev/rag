# Multistage build using Astral's uv
# Builder stage
FROM python:3.13-slim AS builder

# Install uv binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Compile bytecode for faster startup
ENV UV_COMPILE_BYTECODE=1

# Copy dependencies list and lockfile
COPY pyproject.toml uv.lock ./

# Mount cache directory for faster dependency resolution
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# Copy package source code
COPY src/ ./src/
COPY README.md ./

# Build and sync the project package
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# Runner stage
FROM python:3.13-slim

WORKDIR /app

# Copy virtual environment from builder stage
COPY --from=builder /app/.venv /app/.venv

# Copy source files
COPY src/ /app/src/

# Add virtual environment to PATH
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 9050

# Run uvicorn server pointing to app package
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9050"]
