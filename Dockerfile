FROM python:3.12-slim

LABEL org.opencontainers.image.title="baby-names-etl"
LABEL org.opencontainers.image.description="ETL pipeline for the SSA baby names dataset"
LABEL org.opencontainers.image.source="https://github.com/kpaysse06-netizen/baby-names-etl"

WORKDIR /app

# Keep Python output unbuffered so logs show up immediately in `docker run`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dependencies first, code after, so code changes don't reinstall packages.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY pipeline/ pipeline/
COPY tests/ tests/
COPY data/ data/

# Output is written here; mount a host folder to keep it after the container exits.
VOLUME ["/app/output"]

# Default: run the complete pipeline on the bundled sample data.
# Run the tests instead with: docker run --rm baby-names-etl pytest -v
CMD ["python", "-m", "pipeline", "--source", "data/sample", "--output", "output"]
