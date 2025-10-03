import re
import os
import yaml
from datetime import datetime
import csv

from exhibit_monitor.utils import logger

CONFIG_FILE = "exhibit_monitor/config/format.yml"
PROCESSED_FILES_DIR = "exhibit_monitor/processed_files"

def load_config():
    """
    Loads the configuration from the format.yml file.
    """
    try:
        with open(CONFIG_FILE, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.error(f"Configuration file not found at {CONFIG_FILE}")
        return None
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML configuration file: {e}")
        return None

def validate_file_pre_processing(filepath):
    """
    Validates a file before processing based on its name, arrival time, and duplicity.
    Returns (is_valid, reason, matching_config)
    """
    config = load_config()
    if not config:
        return False, "Failed to load configuration.", None

    filename = os.path.basename(filepath)
    matching_config = None

    # 1. Find Matching Rule
    for file_format in config.get('file_formats', []):
        if re.match(file_format['fileNamePattern'], filename):
            matching_config = file_format
            break

    if not matching_config:
        return False, f"No matching rule found for file: {filename}", None

    # 2. Check Arrival Time
    try:
        file_creation_timestamp = os.path.getctime(filepath)
        file_creation_time = datetime.fromtimestamp(file_creation_timestamp).time()
        
        arrival_time_str = matching_config['timeToArrive']
        arrival_hour, arrival_minute = map(int, arrival_time_str.split(':'))
        configured_arrival_time = datetime.now().replace(hour=arrival_hour, minute=arrival_minute, second=0, microsecond=0).time()

        if file_creation_time > configured_arrival_time:
            return False, f"File {filename} arrived after the configured time {arrival_time_str}.", matching_config
    except Exception as e:
        return False, f"Error checking file arrival time for {filename}: {e}", matching_config

    # 3. Check for Duplicity
    processed_filepath = os.path.join(PROCESSED_FILES_DIR, filename)
    if os.path.exists(processed_filepath):
        return False, f"File {filename} has already been processed.", matching_config

    return True, "File is valid for processing.", matching_config

def validate_line(line, line_number, file_config):
    """
    Validates a single line from an input file based on the file's configuration.
    Returns (is_valid, error_message)
    """
    try:
        # The line must be a comma-separated value (CSV) string.
        # Use csv.reader to handle potential commas within quoted fields.
        reader = csv.reader([line])
        fields = next(reader)
    except StopIteration:
        return False, "Empty line."
    except Exception as e:
        return False, f"Invalid CSV format: {e}"

    configured_fields = file_config['fields']

    # The number of fields in the line must exactly match the number of fields defined in the file_config.
    if len(fields) != len(configured_fields):
        return False, f"Number of fields ({len(fields)}) does not match expected ({len(configured_fields)})."

    # For each field in the line, its length must not exceed the maxlength specified in the file_config.
    for i, field_value in enumerate(fields):
        field_name = configured_fields[i]['name']
        max_length = configured_fields[i]['maxlength']
        if len(field_value) > max_length:
            return False, f"Field '{field_name}' at position {i+1} exceeds max length of {max_length} (actual: {len(field_value)})."

    return True, None
