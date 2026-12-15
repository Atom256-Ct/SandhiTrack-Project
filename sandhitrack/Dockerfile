FROM python:3.13-slim
WORKDIR /app
COPY requirements-api.txt ./
RUN pip install --no-cache-dir -r requirements-api.txt && mkdir /app/local && chown 10001 /app/local
COPY *.py ./
COPY web web
COPY docs docs
COPY data data
COPY scripts scripts
USER 10001
CMD ["python", "scripts/container_app.py"]
