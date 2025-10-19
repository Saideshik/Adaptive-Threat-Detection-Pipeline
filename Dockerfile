FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV OPENSEARCH_HOST=http://opensearch:9200
CMD ["python", "consumers/consumer_main.py"]
