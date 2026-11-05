FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py metrics.py ./
EXPOSE 5000 9090
# Default command is overridden in K8s, but we set it for the main app
CMD ["python", "app.py"]