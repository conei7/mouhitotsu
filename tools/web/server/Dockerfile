FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 DATA_DIR=/app/data PORT=8000
WORKDIR /app
COPY server.py /app/server.py
RUN useradd -u 1000 -m app && mkdir -p /app/data && chown app /app/data
USER app
EXPOSE 8000
CMD ["python", "/app/server.py"]
