# Container for the planner web server. Build from the project folder:
#   1. provide the metadata directory as a read-only volume at /app/data/raw
#   2. docker build -t trip-planner .
#   3. docker run -p 8000:8000 -v "$PWD/data/raw:/app/data/raw:ro" trip-planner
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=8000
COPY planner ./planner
COPY web ./web
RUN mkdir -p /app/data/raw
EXPOSE 8000
CMD ["python", "-m", "planner.server", "--data", "data/raw"]
