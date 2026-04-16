import logging
from pathlib import Path

from pythonjsonlogger import jsonlogger


_logger = None


def get_logger() -> logging.Logger:
    global _logger
    if _logger is None:
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / "trading_bot.log"

        _logger = logging.getLogger("trading_bot")
        _logger.setLevel(logging.INFO)

        if not _logger.handlers:
            handler = logging.FileHandler(log_file)
            handler.setLevel(logging.INFO)

            formatter = jsonlogger.JsonFormatter(
                fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
                json_ensure_ascii=False,
            )
            handler.setFormatter(formatter)
            _logger.addHandler(handler)

    return _logger


def setup_logging() -> logging.Logger:
    return get_logger()