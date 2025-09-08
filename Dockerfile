# Multi-stage build for production
FROM python:3.11-slim as builder

WORKDIR /build
COPY requirements_enhanced.txt .
RUN pip install --no-cache-dir --user -r requirements_enhanced.txt

# Production stage
FROM python:3.11-slim

# Create non-root user
RUN groupadd -r medicare && useradd -r -g medicare medicare

# Set working directory
WORKDIR /app

# Copy dependencies from builder
COPY --from=builder /root/.local /home/medicare/.local

# Copy application code
COPY --chown=medicare:medicare . .

# Create necessary directories
RUN mkdir -p logs data models && chown -R medicare:medicare /app

# Switch to non-root user
USER medicare

# Add local bin to PATH
ENV PATH=/home/medicare/.local/bin:$PATH

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/health')" || exit 1

# Expose port
EXPOSE 5000

# Run application
CMD ["python", "enhanced_secure_main.py"]
