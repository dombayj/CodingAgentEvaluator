FROM python:3.12-slim

# Set working directory inside the container
WORKDIR /app

# Install pytest once at image build time so containers start faster
# Instead of pip installing on every single run
RUN pip install --no-cache-dir pytest pytest-json-report

# The actual repo files are NOT copied here
# They get mounted at runtime via the volume flag
# This image is just a clean Python + pytest environment

# Default command — runner.py overrides this per container anyway
CMD ["pytest", "tests/", "-v", "--tb=short"]