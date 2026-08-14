import logging
import sys

from pythonjsonlogger import jsonlogger


def setup_logging(service_name: str, level: str = "INFO") -> None:
    """Configure the root logger to emit structured JSON lines to stdout.

    Call this once at service startup. Every log record will include
    `service_name` so logs from different services can be told apart
    once they land in a shared aggregator.
    """
    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level", "name": "logger"},
    )
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(level)


def get_logger(service_name: str) -> logging.LoggerAdapter:
    """Return a logger that automatically stamps every record with the service name."""
    return logging.LoggerAdapter(logging.getLogger(service_name), {"service": service_name})
