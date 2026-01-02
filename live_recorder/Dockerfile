# Dockerfile for Live Meeting Recorder
FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    libgl1-mesa-glx \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .
COPY live_recorder/requirements_live.txt ./live_recorder/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r live_recorder/requirements_live.txt

# Copy application files
COPY . .

# Create necessary directories
RUN mkdir -p live_recorder/recordings \
    live_recorder/uploads \
    outputs \
    logs

# Expose Streamlit port
EXPOSE 8501

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Run Live Recorder UI
CMD ["python", "-m", "streamlit", "run", "live_recorder/live_recorder_app.py"]
