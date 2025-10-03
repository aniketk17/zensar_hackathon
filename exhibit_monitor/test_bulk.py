import os
import requests
import time
import random

# Configuration
BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
INPUT_FILES_DIR = os.path.join(BASE_DIR, "exhibit_monitor", "input_files")
API_URL = "http://127.0.0.1:8000/process-file/"
NUM_FILES_TO_GENERATE = 5
RECORDS_PER_FILE = 10

def generate_sample_file(file_name, num_records):
    filepath = os.path.join(INPUT_FILES_DIR, file_name)
    with open(filepath, 'w') as f:
        for i in range(num_records):
            customer_name = f"Customer{i}_{random.randint(1000, 9999)}"
            address = f"{random.randint(1, 999)} Main St, City{random.randint(1, 10)}"
            
            # Introduce some invalid data for testing
            if i % 3 == 0: # Every 3rd record will have an invalid order value length
                order_value = str(random.randint(1000000000, 999999999999999999999)) # Exceeds max length 10
            else:
                order_value = str(random.randint(1, 999))

            f.write(f"{customer_name},\"{address}\",{order_value}\n")
    print(f"Generated file: {filepath}")
    return file_name

def run_bulk_test():
    print("Starting bulk test...")
    generated_files = []

    # Ensure input directory exists
    os.makedirs(INPUT_FILES_DIR, exist_ok=True)

    # Generate files
    for i in range(NUM_FILES_TO_GENERATE):
        file_name = f"A_bulk_test_{i}.txt"
        generated_files.append(generate_sample_file(file_name, RECORDS_PER_FILE))

    print("\nTriggering processing via API...")
    for file_name in generated_files:
        payload = {"filepath": file_name}
        try:
            response = requests.post(API_URL, json=payload, timeout=30) # Increased timeout
            response.raise_for_status()  # Raise an exception for HTTP errors
            print(f"Successfully triggered processing for {file_name}: {response.json()}")
        except requests.exceptions.RequestException as e:
            print(f"Error triggering processing for {file_name}: {e}")
        time.sleep(1) # Small delay between requests

    print("\nBulk test complete. Check logs, output/ and exhibit_monitor.db for results.")

if __name__ == "__main__":
    # Ensure the FastAPI server and file monitor are running before executing this script
    run_bulk_test()
