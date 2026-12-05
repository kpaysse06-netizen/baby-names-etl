FROM python:3.12-slim

WORKDIR /app

# Keep Python output unbuffered so logs show up immediately in `docker run`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY pipeline/ pipeline/
COPY tests/ tests/
COPY data/sample/ data/sample/

# The SQLite database is written here; mount a volume to keep it on the host.
VOLUME ["/app/output"]

# Default: run the pipeline on the bundled sample data.
# Run the tests instead with: docker run --rm baby-names-etl pytest
CMD ["python", "-m", "pipeline", "--source", "data/sample", "--db", "output/baby_names.db"]
