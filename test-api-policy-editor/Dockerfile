FROM python:3.12.11-slim

RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --no-create-home appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appgroup server.py .

USER appuser

ENV HOST=0.0.0.0
ENV PORT=8012
EXPOSE 8012

CMD ["python", "server.py"]
