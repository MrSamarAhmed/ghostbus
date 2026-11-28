FROM node:22-bookworm-slim AS console
WORKDIR /console
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GHOSTBUS_DB=/data/ghostbus.sqlite
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock \
    && groupadd --system ghostbus \
    && useradd --system --gid ghostbus ghostbus \
    && install -d -o ghostbus -g ghostbus /data
COPY backend ./backend
COPY --from=console /console/dist ./frontend/dist
USER ghostbus
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=4s --start-period=5s \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8000') + '/api/health', timeout=3).read()"]
CMD ["sh", "-c", "exec python -m uvicorn backend.app:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
