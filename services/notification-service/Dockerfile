FROM python:3.12-slim

WORKDIR /app/services/notification-service

COPY libs/common /app/libs/common
COPY services/notification-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/notification-service/app ./app
COPY services/notification-service/alembic ./alembic
COPY services/notification-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
