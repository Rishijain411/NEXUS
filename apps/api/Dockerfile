FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml ./
COPY nexus/ ./nexus/
COPY pipelines/ ./pipelines/
COPY models/ ./models/
COPY apps/api/ ./apps/api/
COPY data/fixtures/ ./data/fixtures/

# Install dependencies
RUN pip install --no-cache-dir \
    fastapi>=0.111 \
    uvicorn[standard]>=0.29 \
    pydantic>=2.7 \
    xgboost>=2.0 \
    scikit-learn>=1.4 \
    numpy>=1.26 \
    mlflow>=2.13

EXPOSE 8000

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
