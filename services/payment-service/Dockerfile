FROM python:3.12-slim

WORKDIR /app/services/payment-service

COPY libs/common /app/libs/common
COPY services/payment-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/payment-service/app ./app
COPY services/payment-service/alembic ./alembic
COPY services/payment-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
