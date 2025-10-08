# Dockerfile
FROM python:3.10-slim

# Set environment variables
ENV PYTHONUNBUFFERED 1
ENV STREAMLIT_SERVER_PORT 8501

# Install system dependencies
# (Build essentials needed for some Python packages like torch/pandas compilation)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy application files
WORKDIR /app
COPY requirements.txt .
# Install Python packages
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application (including app.py, llm_analysis.py, and the utils folder)
COPY . .

# Expose the Streamlit port
EXPOSE 8501

# Command to run the Streamlit app
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.enableCORS", "false", "--server.enableXsrfProtection", "false"]