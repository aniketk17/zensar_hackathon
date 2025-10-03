import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from exhibit_monitor.file_processor import process_new_file
from exhibit_monitor.utils import logger

INPUT_FILES_DIR = "exhibit_monitor/input_files"

class NewFileHandler(FileSystemEventHandler):
    """
    Handles file system events, specifically for new file creation.
    """
    def on_created(self, event):
        if not event.is_directory:
            filepath = os.path.abspath(event.src_path)
            logger.info(f"Detected new file by watchdog: {filepath}")
            # For bulk testing via API, prevent watchdog from initiating processing directly
            # The API will trigger process_new_file.
            # time.sleep(1) 
            # process_new_file(filepath)

def main():
    """
    Main entry point to start the file system monitoring service.
    """
    logger.info("Exhibit Monitor service started.")
    logger.info(f"Monitoring directory: {INPUT_FILES_DIR}")

    os.makedirs(INPUT_FILES_DIR, exist_ok=True)

    event_handler = NewFileHandler()
    observer = Observer()
    observer.schedule(event_handler, INPUT_FILES_DIR, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Exhibit Monitor service stopped by user.")
    observer.join()

if __name__ == "__main__":
    main()
