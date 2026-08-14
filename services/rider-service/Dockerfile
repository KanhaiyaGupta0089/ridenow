FROM python:3.12-slim

WORKDIR /app/services/rider-service

COPY libs/common /app/libs/common
COPY services/rider-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/rider-service/app ./app
COPY services/rider-service/alembic ./alembic
COPY services/rider-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
