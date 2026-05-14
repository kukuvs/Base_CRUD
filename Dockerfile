FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install --yes --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY . .

RUN pip install --no-cache-dir ".[dev]"

RUN cp docker/entrypoint.sh /usr/local/bin/base-crud-entrypoint.sh \
    && sed -i 's/\r$//' /usr/local/bin/base-crud-entrypoint.sh \
    && chmod +x /usr/local/bin/base-crud-entrypoint.sh

ENTRYPOINT ["/usr/local/bin/base-crud-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
