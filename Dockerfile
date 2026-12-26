# Multi-stage production Dockerfile for EduPro Dashboard
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final Runtime Stage
FROM python:3.11-slim as runner

WORKDIR /app

# Install curl for HEALTHCHECK
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r edupro && useradd -r -g edupro -u 1001 edupro

# Copy python dependencies from builder
COPY --from=builder /root/.local /home/edupro/.local
ENV PATH=/home/edupro/.local/bin:$PATH
ENV PYTHONPATH=/app/src:$PYTHONPATH
ENV PYTHONUNBUFFERED=1

# Copy application files
COPY src/ /app/src/
COPY app/ /app/app/
COPY data/ /app/data/
COPY .streamlit/ /app/.streamlit/

# Set ownership
RUN chown -R edupro:edupro /app /home/edupro

USER edupro

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
