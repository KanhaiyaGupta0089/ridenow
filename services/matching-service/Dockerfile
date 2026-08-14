FROM python:3.12-slim

WORKDIR /app/services/matching-service

COPY libs/common /app/libs/common
COPY services/matching-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/matching-service/app ./app
COPY services/matching-service/alembic ./alembic
COPY services/matching-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
