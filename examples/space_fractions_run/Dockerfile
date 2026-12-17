# Space Fractions — desktop application image.
FROM python:3.11-slim

WORKDIR /app

# Tkinter is required for the desktop GUI.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tk \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

# Default to the desktop app; use `docker run ... pytest` for the test suite.
CMD ["python", "src/main.py"]
