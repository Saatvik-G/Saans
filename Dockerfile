# =============================================================================
# Stage 1: Build React 18 + TypeScript + Tailwind CSS Static Bundle
# =============================================================================
FROM node:22-alpine AS frontend-builder

WORKDIR /build

COPY package.json tsconfig.json vite.config.ts tailwind.config.js postcss.config.js ./
RUN npm install --no-audit --no-fund

COPY frontend ./frontend
RUN npm run build

# =============================================================================
# Stage 2: Production Python 3.12 Runtime (Non-Root User, Single Container)
# =============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    PORT=8080

WORKDIR /app

# Create non-root user and group
RUN groupadd --gid 10001 saans && \
    useradd --uid 10001 --gid saans --shell /sbin/nologin --create-home saans

COPY pyproject.toml README.md ./
COPY backend ./backend
COPY evals ./evals

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Copy built static assets from Stage 1
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN chown -R saans:saans /app
USER saans

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz')"

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
