from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import os
import threading
from exhibit_monitor.file_processor import process_new_file
from exhibit_monitor.main import main as start_monitor_service
from exhibit_monitor.utils import logger

app = FastAPI()

class FileProcessRequest(BaseModel):
    filepath: str

@app.post("/process-file/")
async def process_file_endpoint(request: FileProcessRequest):
    """
    API endpoint to manually trigger the processing of a specified file.
    """
    filepath = os.path.join("exhibit_monitor", "input_files", os.path.basename(request.filepath))
    if not os.path.exists(filepath):
        logger.error(f"Attempted to process non-existent file: {filepath}")
        raise HTTPException(status_code=404, detail=f"File not found: {request.filepath}")
    
    logger.info(f"API request to process file: {filepath}")
    # Run file processing in a separate thread to avoid blocking the API
    processing_thread = threading.Thread(target=process_new_file, args=(filepath,))
    processing_thread.start()
    
    return {"message": f"File {request.filepath} submitted for processing.", "status": "accepted"}

@app.get("/status/")
async def get_status():
    """
    API endpoint to get the status of the Exhibit Monitor service.
    """
    # In a real-world scenario, you might have a more robust way to check the monitor's status
    # For this example, we'll just indicate if the API is running.
    return {"service_status": "API is running", "monitor_status": "Running in background (check logs for details)"}

# Function to run the FastAPI app separately if needed, or it can be run via uvicorn command
def start_api():
    logger.info("Starting FastAPI application...")
    uvicorn.run(app, host="0.0.0.0", port=8000)

# You might want to run the watchdog monitor and FastAPI in separate processes
# For simplicity, if main.py is run, it will only start the watchdog.
# To run both, you would typically use a process manager or start them separately.
# For development, you can run uvicorn api:app --reload in one terminal
# and python main.py in another.

# Optionally, start the watchdog monitor in a separate thread when the API starts
# This is a simple way for demonstration, but for production, consider separate processes.
# monitor_thread = threading.Thread(target=start_monitor_service)
# monitor_thread.daemon = True
# monitor_thread.start()
