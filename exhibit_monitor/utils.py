import logging
import os
from datetime import datetime

def setup_logging():
    """
    Configures the logging module to write logs to both the console and the logs/app.log file.
    """
    log_directory = "exhibit_monitor/logs"
    os.makedirs(log_directory, exist_ok=True)
    log_file_path = os.path.join(log_directory, "app.log")

    # Create a logger
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)

    # Create handlers
    c_handler = logging.StreamHandler()
    f_handler = logging.FileHandler(log_file_path)

    # Set levels
    c_handler.setLevel(logging.INFO)
    f_handler.setLevel(logging.DEBUG)

    # Create formatters and add them to handlers
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    c_handler.setFormatter(formatter)
    f_handler.setFormatter(formatter)

    # Add handlers to the logger
    if not logger.handlers: # Prevent adding multiple handlers if setup_logging is called multiple times
        logger.addHandler(c_handler)
        logger.addHandler(f_handler)
    return logger

# Initialize logger for global use
logger = setup_logging()
