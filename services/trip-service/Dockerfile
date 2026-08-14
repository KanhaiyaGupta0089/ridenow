FROM python:3.12-slim

WORKDIR /app/services/trip-service

COPY libs/common /app/libs/common
COPY services/trip-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/trip-service/app ./app
COPY services/trip-service/alembic ./alembic
COPY services/trip-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
