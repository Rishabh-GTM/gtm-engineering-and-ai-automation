FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY migrations ./migrations
COPY mock_mcp ./mock_mcp
COPY worker ./worker
COPY examples ./examples
RUN useradd -m gatea && mkdir -p /srv/storage && chown gatea /srv/storage
USER gatea
EXPOSE 8000
CMD ["sh", "-c", "python -m app.migrate && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2"]
