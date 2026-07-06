FROM python:3.11-slim

WORKDIR /app

# Install system utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download NLTK datasets directly into the container storage
RUN python -m nltk.downloader punkt wordnet stopwords

# Copy all files from your local directory to the container
COPY . .

# Hugging Face Spaces open port 7860 by default
EXPOSE 7860

# Run your app using Flask's production-ready terminal execution string
CMD ["python", "-m", "flask", "run", "--host=0.0.0.0", "--port=7860"]