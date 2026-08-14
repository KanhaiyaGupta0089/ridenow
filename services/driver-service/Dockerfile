FROM python:3.12-slim

WORKDIR /app/services/driver-service

COPY libs/common /app/libs/common
COPY services/driver-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/driver-service/app ./app
COPY services/driver-service/alembic ./alembic
COPY services/driver-service/alembic.ini .

EXPOSE 8000

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
