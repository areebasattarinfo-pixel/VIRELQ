
from prometheus_client import Counter, Gauge, Histogram

# Total successfully processed batches
batches_processed_total = Counter(
    "batches_processed_total",
    "Total number of successfully processed batches"
)

# Total failed batches
batches_failed_total = Counter(
    "batches_failed_total",
    "Total number of failed batches"
)

# Time taken to process a batch
batch_processing_seconds = Histogram(
    "batch_processing_seconds",
    "Time spent processing batches in seconds"
)

# Total rows successfully written to database
rows_written_total = Counter(
    "rows_written_total",
    "Total number of rows written to database"
)

# Number of workers currently processing batches
worker_busy = Gauge(
    "worker_busy",
    "Number of workers currently processing batches"
)
