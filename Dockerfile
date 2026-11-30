# 1) Сборка мини-приложения
FROM node:22-alpine AS webapp
WORKDIR /webapp
COPY webapp/package.json webapp/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY webapp/ ./
RUN npm run build

# 2) Сервер: API + бот + отдача собранного фронтенда
FROM python:3.13-slim
WORKDIR /app/backend
ENV PYTHONUNBUFFERED=1 \
    STATIC_DIR=/app/webapp/dist \
    DATABASE_URL=sqlite+aiosqlite:////app/data/app.db \
    MEDIA_DIR=/app/data/media
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=webapp /webapp/dist /app/webapp/dist
VOLUME /app/data
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
