FROM python:3.11-slim-bookworm

# Install basic tools
RUN apt-get update && apt-get install -y \
    git \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs

# Set working directory
WORKDIR /workspace

# Install common python packages
RUN pip install --no-cache-dir pytest requests pydantic

# Default command
CMD ["bash"]
