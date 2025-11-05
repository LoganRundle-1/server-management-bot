FROM python:3.11-slim

WORKDIR /app

# Install Docker CLI dependencies and Docker client
RUN apt-get update && \
    apt-get install -y ca-certificates curl gnupg lsb-release && \
    mkdir -p /etc/apt/keyrings && \
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null && \
    apt-get update && \
    apt-get install -y docker-ce-cli && \
    rm -rf /var/lib/apt/lists/*
    

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN which docker && docker --version


COPY start.py .
COPY requirements.txt .
COPY local.py .
COPY vps.py .



CMD ["python", "start.py"]
