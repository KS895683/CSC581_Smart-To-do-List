from prometheus_client import start_http_server, Counter
import time

# Define a metric to track
REQUESTS = Counter('nlp_requests_total', 'Total NLP requests processed')

if __name__ == '__main__':
    # Start up the server to expose the metrics on port 9090
    start_http_server(9090)
    print("Metrics sidecar running on port 9090")
    while True:
        time.sleep(10)
        