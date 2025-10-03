import os
import shutil
import time
import sqlite3
import csv

from exhibit_monitor.validator import validate_file_pre_processing, validate_line, load_config
from exhibit_monitor.utils import logger

# Base directory for the exhibit_monitor package (where this file resides)
EXHIBIT_MONITOR_DIR = os.path.dirname(os.path.abspath(__file__))

INPUT_FILES_DIR = os.path.join(EXHIBIT_MONITOR_DIR, "input_files")
PROCESSED_FILES_DIR = os.path.join(EXHIBIT_MONITOR_DIR, "processed_files")
ERROR_FILE = os.path.join(EXHIBIT_MONITOR_DIR, "error.txt")
OUTPUT_DIR = os.path.join(EXHIBIT_MONITOR_DIR, "output")
DB_FILE = os.path.join(EXHIBIT_MONITOR_DIR, 'exhibit_monitor.db')

# Ensure all necessary directories exist
os.makedirs(INPUT_FILES_DIR, exist_ok=True)
os.makedirs(PROCESSED_FILES_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def _create_and_insert_to_db(table_name, fields_config, records):
    """
    Connects to the SQLite database, creates a table if it doesn't exist,
    and inserts the provided records.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()

        # Dynamically create table schema based on fields_config
        columns = []
        for field in fields_config:
            # For simplicity, all fields will be TEXT in SQLite
            columns.append(f"{field['name']} TEXT")
        
        create_table_sql = f"CREATE TABLE IF NOT EXISTS {table_name} (id INTEGER PRIMARY KEY AUTOINCREMENT, {', '.join(columns)})"
        logger.debug(f"Executing SQL: {create_table_sql}")
        cursor.execute(create_table_sql)

        # Prepare insert statement
        placeholders = ', '.join(['?' for _ in fields_config])
        column_names = ', '.join([field['name'] for field in fields_config])
        insert_sql = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"
        logger.debug(f"Insert SQL: {insert_sql}")

        # Prepare records for insertion (splitting CSV lines into tuples)
        data_to_insert = []
        for record_line in records:
            reader = csv.reader([record_line])
            data_to_insert.append(tuple(next(reader)))

        cursor.executemany(insert_sql, data_to_insert)
        conn.commit()
        logger.info(f"Successfully inserted {len(records)} records into table {table_name}.")
    except sqlite3.Error as e:
        logger.error(f"SQLite error during database operation for table {table_name}: {e}")
    except Exception as e:
        logger.error(f"An unexpected error occurred during database operation for table {table_name}: {e}")
    finally:
        if conn:
            conn.close()

def get_file_size_stable(filepath, stability_checks=3, delay_seconds=1):
    """
    Checks if a file's size is stable over a few seconds to ensure it's fully written.
    """
    initial_size = -1
    for _ in range(stability_checks):
        current_size = os.path.getsize(filepath)
        if initial_size == -1:
            initial_size = current_size
        elif current_size != initial_size:
            initial_size = current_size  # Size changed, reset and continue
            logger.info(f"File {filepath} size changed during stability check. Retrying...")
        time.sleep(delay_seconds)
    return initial_size == os.path.getsize(filepath)


def process_new_file(filepath):
    """
    Processes a newly created file: validates, processes line-by-line,
    writes valid/invalid data, and moves the file.
    """
    logger.info(f"Attempting to process new file: {filepath}")

    # Step 1: Prevent processing a file that is still being written to
    logger.debug(f"Checking file stability for {filepath}...")
    if not get_file_size_stable(filepath):
        logger.warning(f"File {filepath} is still being written to. Skipping processing for now.")
        return
    logger.debug(f"File {filepath} size is stable.")

    # Step 2: Call validator.validate_file_pre_processing
    logger.debug(f"Starting pre-processing validation for {filepath}...")
    is_valid_file, reason, matching_config = validate_file_pre_processing(filepath)

    if not is_valid_file:
        logger.warning(f"File pre-processing validation failed for {filepath}: {reason}")
        try:
            os.remove(filepath)
            logger.info(f"Deleted invalid file from input_files/: {filepath}")
        except OSError as e:
            logger.error(f"Error deleting invalid file {filepath}: {e}")
        return

    logger.info(f"File {filepath} passed pre-processing validation. Matching config: {matching_config['name']}")

    valid_records = []
    invalid_line_info = []
    
    # Ensure outfileName directory exists
    # The output_filepath will now be relative to EXHIBIT_MONITOR_DIR
    output_filepath = os.path.join(OUTPUT_DIR, os.path.basename(matching_config['outfileName']))

    # output_dir = os.path.dirname(output_filepath) # Not needed as OUTPUT_DIR is already ensured
    # os.makedirs(output_dir, exist_ok=True) # Not needed as OUTPUT_DIR is already ensured
    logger.debug(f"Output directory {OUTPUT_DIR} ensured to exist.")

    # Step 3: If validation succeeds, proceed with line-by-line processing.
    logger.debug(f"Starting line-by-line processing for {filepath}...")
    try:
        with open(filepath, 'r') as infile:
            for line_number, line in enumerate(infile, 1):
                line = line.strip()
                if not line:
                    continue  # Skip empty lines

                is_valid_line, error_message = validate_line(line, line_number, matching_config)

                if is_valid_line:
                    valid_records.append(line)
                else:
                    error_string = f"{filepath}:{line_number}: {error_message} - Data: {line}"
                    invalid_line_info.append(error_string)
                    logger.warning(f"Invalid line in {filepath}: {error_string}")
        logger.info(f"Finished line-by-line processing for {filepath}. Valid records: {len(valid_records)}, Invalid lines: {len(invalid_line_info)}")
    except IOError as e:
        logger.error(f"Error reading input file {filepath}: {e}")
        return
    except Exception as e:
        logger.error(f"An unexpected error occurred during line processing for {filepath}: {e}")
        return

    # Step 4: After processing all lines
    logger.debug(f"Starting post-processing for {filepath}...")
    try:
        # Append all entries from invalid_line_info to the central error.txt file.
        if invalid_line_info:
            # Use the pre-defined ERROR_FILE path
            with open(ERROR_FILE, 'a') as errorfile:
                for error_line in invalid_line_info:
                    errorfile.write(error_line + '\n')
            logger.info(f"Logged {len(invalid_line_info)} invalid lines to {ERROR_FILE}")

        # Append all records from valid_records to the outfileName specified in the config.
        if valid_records:
            # Insert into SQLite database
            table_name = matching_config['name'].replace(" ", "_").lower() # e.g., "customer_data_type_a"
            _create_and_insert_to_db(table_name, matching_config['fields'], valid_records)

            # Original text file output (can be removed if DB is the only target)
            with open(output_filepath, 'a') as outfile:
                for record in valid_records:
                    outfile.write(record + '\n')
            logger.info(f"Appended {len(valid_records)} valid records to {output_filepath}")

        # Move the original input file from input_files/ to processed_files/
        processed_file_destination = os.path.join(PROCESSED_FILES_DIR, os.path.basename(filepath))
        shutil.move(filepath, processed_file_destination)
        logger.info(f"Successfully processed and moved {filepath} to {processed_file_destination}")

    except IOError as e:
        logger.error(f"Error writing output or moving file for {filepath}: {e}")
    except Exception as e:
        logger.error(f"An unexpected error occurred during post-processing for {filepath}: {e}")
