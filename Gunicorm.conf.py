import multiprocessing, os

workers = (multiprocessing.cpu_count() * 2) + 1
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
threads = 2
bind = f"0.0.0.0: {
  os.getenv('PORT', '8000')}"
backlog = 2048
timeout = 30
keepalive = 5
graceful_timeout = 30
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info")
preload_app = True
max_requests = 10000
max_requests_jitter = 1000
limit_request_line = 4096
limit_request_fields = 100
limit_request_field_size = 8190

def on_starting(server):
print(f"🚀 Fraximus Tech starting with {
  workers
} workers on {
  bind
}")