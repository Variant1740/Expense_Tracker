from loguru import logger   # Loguru is a third-party logging library that improves on Python's built-in
                            # 'logging' module with simpler config, color support, and structured output.
                            # Reference: https://loguru.readthedocs.io/en/stable/
import sys                  # sys.stderr: standard error stream — used to print logs separately from normal output
import os                   # os.makedirs: creates directories; used to ensure the logs folder exists before writing

# ── Create logs folder ────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)  # exist_ok=True prevents an error if the folder already exists.
                                    # Without this, the app would crash on startup if 'logs/' is missing.

# ── Remove Loguru's default handler ──────────────────────────────────────────
logger.remove()             # Loguru adds a default stderr handler at import time.
                            # We remove it here so we can add our own custom-configured handlers below,
                            # avoiding duplicate log entries.
                            # Reference: https://loguru.readthedocs.io/en/stable/api/logger.html#loguru._logger.Logger.remove

# ── Colorful terminal handler ─────────────────────────────────────────────────
logger.add(
    sys.stderr,             # Output destination: standard error stream (visible in terminal)
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "  # Timestamp in green for readability
        "<level>{level: <8}</level> | "                  # Log level (INFO, ERROR, etc.), left-aligned in 8 chars
        "<level>{message}</level>"                       # The actual log message, colored by level
    ),
    colorize=True,          # Enables ANSI color codes in the terminal output
    level="INFO"            # Only log messages at INFO level and above (INFO, SUCCESS, WARNING, ERROR, CRITICAL)
                            # DEBUG messages will be silently ignored — good for production
)

# ── Rotating file handler ─────────────────────────────────────────────────────
logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",  # Log file path; {time:...} creates a new file each day automatically
    rotation="500 MB",                  # Start a new log file once the current one reaches 500 MB
    retention="10 days",                # Automatically delete log files older than 10 days to save disk space
    compression="zip",                  # Compress old log files to .zip to reduce storage usage
    level="INFO"                        # Same minimum level as the terminal handler
)

__all__ = ["logger"]        # Explicitly declares what gets exported when someone does 'from utils.logger import *'
                            # This makes the public API of this module clear and intentional
