# Dockerfile
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# make sure the container listens on the port the Space expects
ENV PORT=7860

# start uvicorn on 0.0.0.0:$PORT
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT} --log-level info"]