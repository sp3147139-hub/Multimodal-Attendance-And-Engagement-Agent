# Multi-stage lightweight Python runtime for Multimodal Attendance & Engagement Agent
FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffer outputs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=run.py

WORKDIR /app

# Install system dependencies for OpenCV and audio signal processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source files
COPY . .

# Ensure persistent directories exist
RUN mkdir -p instance uploads/videos uploads/audio uploads/students generated_reports

# Expose Flask (5000) and Streamlit (8501)
EXPOSE 5000 8501

# Default: Boot core Flask application
CMD ["python", "run.py"]
