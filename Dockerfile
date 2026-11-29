FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY lib ./lib
COPY db ./db
COPY scripts ./scripts
COPY tests ./tests

EXPOSE 5000

CMD ["python", "-m", "src.app"]
