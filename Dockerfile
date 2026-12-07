FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
ENV PYTHONPATH=/app/src \
    LADYBUG_DB_PATH=/data/knowledge_graph.lbdb
EXPOSE 8000
# mount your .lbdb at /data and pass keys / CORS_ORIGINS as environment variables
CMD ["uvicorn", "studygraph.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
