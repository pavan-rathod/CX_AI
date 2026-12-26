FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-prod.txt

COPY . .

ENV APP_ENV=production SOCKETIO_ASYNC_MODE=eventlet
EXPOSE 5000

# Socket.IO needs exactly one eventlet worker (scale with a Redis message queue instead)
CMD ["gunicorn", "-k", "eventlet", "-w", "1", "-b", "0.0.0.0:5000", "run:app"]
