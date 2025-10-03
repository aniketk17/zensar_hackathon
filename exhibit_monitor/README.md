# Exhibit Monitor

## Description
The Exhibit Monitor is a robust Python backend service designed to automate the processing of incoming text files. It continuously monitors a designated directory, validates files and their contents against a flexible configuration, and stores the processed data. This application is built to handle large volumes of data efficiently and can adapt to new file formats without requiring code changes.

## Key Features:
-   **File System Monitoring:** Automatically detects new files in a specified input directory.
-   **Configurable Validation:** Uses a YAML configuration (`config/format.yml`) to define rules for file names, arrival times, and data structure, allowing easy adaptation to new formats.
-   **Scalable Processing:** Processes large text files line-by-line to minimize memory usage.
-   **Data Persistence:** Stores valid processed records into an SQLite database.
-   **Error Handling:** Logs invalid data lines to a dedicated `error.txt` file.
-   **FastAPI Integration:** Provides a RESTful API for triggering file processing manually and checking service status.

## Setup
To get the Exhibit Monitor project up and running, follow these steps:

1.  **Clone the Repository (if applicable):**
    ```bash
    git clone <repository_url>
    cd exhibit_monitor
    ```

2.  **Create and Activate a Python Virtual Environment:**
    It's highly recommended to use a virtual environment to manage project dependencies.
    ```bash
    # Create the virtual environment
    python -m venv venv

    # Activate the virtual environment
    # On Windows:
    .\venv\Scripts\activate
    # On macOS/Linux:
    # source venv/bin/activate
    ```
    *You should see `(venv)` at the beginning of your terminal prompt once activated.*

3.  **Install Required Libraries:**
    With your virtual environment activated, install all necessary Python packages:
    ```bash
    pip install -r requirements.txt
    ```

## How to Run the Application
The Exhibit Monitor consists of two main services: the **File Monitor** (which watches for new files) and the **FastAPI Service** (which provides a web API). For proper operation, both should be run concurrently.

**Important:** To ensure correct module recognition, both services must be started from the **parent directory** of `exhibit_monitor` (i.e., `D:\Zensar`).

### 1. Start the FastAPI Service (Terminal 1)

Open your first terminal window, navigate to `D:\Zensar`, activate the virtual environment, and run:

```bash
cd D:\Zensar
.\exhibit_monitor\venv\Scripts\activate
uvicorn exhibit_monitor.api:app --host 0.0.0.0 --port 8000 --reload
```

This will start the API server on `http://127.0.0.1:8000`. You can access the interactive API documentation (Swagger UI) at `http://127.0.0.1:8000/docs`.

### 2. Start the File Monitor Service (Terminal 2)

Open a **separate, new** terminal window, navigate to `D:\Zensar`, activate the virtual environment, and run:

```bash
cd D:\Zensar
.\exhibit_monitor\venv\Scripts\activate
python -m exhibit_monitor.main
```

This service will start monitoring the `exhibit_monitor/input_files/` directory. Files detected here will be processed **only when triggered via the FastAPI endpoint during testing/bulk operations** (as configured to prevent race conditions during API-driven tests).

## Configuration (config/format.yml)
The `config/format.yml` file is central to defining how the Exhibit Monitor processes files. It allows you to specify rules for different types of input files.

Each `file_format` entry defines:
-   `name`: A descriptive name for the file type.
-   `fileNamePattern`: A regular expression to match incoming filenames.
-   `timeToArrive`: The latest acceptable creation time for a file (HH:MM format).
-   `outfileName`: The path (within `exhibit_monitor/output/`) where valid records will be appended.
-   `fields`: A list of expected data fields for each line, including `name` and `maxlength` validation rules.

```yaml
file_formats:
  - name: "Customer Data Type A"
    fileNamePattern: "^A.*\.txt$"  # Matches files like A.txt, A_20251003.txt
    timeToArrive: "23:30"
    outfileName: "output/a.out.txt"
    fields:
      - name: "customername"
        maxlength: 80
      - name: "address"
        maxlength: 120
      - name: "ordervalue"
        maxlength: 10

  - name: "Inventory Data Type B"
    fileNamePattern: "^B_inventory.*\.csv$"
    timeToArrive: "18:00"
    outfileName: "output/b_inventory_out.txt"
    fields:
      - name: "product_id"
        maxlength: 15
      - name: "stock_count"
        maxlength: 5
      - name: "warehouse_location"
        maxlength: 30
```

## Database (SQLite)
Valid processed records are stored in an SQLite database file named `exhibit_monitor.db`, located within the `exhibit_monitor/` directory. Each file format defined in `config/format.yml` corresponds to a table in the database.

To inspect the database contents:
1.  Ensure you have SQLite installed (usually `sqlite3` command-line tool).
2.  Open a terminal and navigate to the `exhibit_monitor/` directory: `cd D:\Zensar\exhibit_monitor`
3.  Connect to the database: `sqlite3 exhibit_monitor.db`
4.  Use SQL commands at the `sqlite>` prompt (e.g., `.tables`, `SELECT * FROM customer_data_type_a;`, `.quit`).

## Bulk Testing
To test the application with multiple files and simulate a real-world scenario, use the `test_bulk.py` script. It generates sample files and triggers their processing via the FastAPI.

1.  Ensure both the FastAPI server and the File Monitor service are running (as described above).
2.  Open a **third, new** terminal window.
3.  Navigate to the parent directory: `cd D:\Zensar`
4.  Activate the virtual environment: `.\exhibit_monitor\venv\Scripts\activate`
5.  Run the bulk test script: `python -m exhibit_monitor.test_bulk`

After running, check the `exhibit_monitor/logs/app.log`, `exhibit_monitor/error.txt`, `exhibit_monitor/output/` directory, and the `exhibit_monitor.db` database for results.

## Project Structure
```
exhibit_monitor/
├── config/
│   └── format.yml          # Main configuration file (using YAML).
├── input_files/              # The directory to be monitored for new files.
├── processed_files/          # Successfully processed files will be moved here.
├── logs/
│   └── app.log             # General application and error logging.
├── output/                   # Directory for processed output files.
│   └── a.out.txt           # Example output file as per config.
├── error.txt                 # A single file to log all invalid data lines from all files.
├── main.py                   # The main entry point to start the monitoring service.
├── file_processor.py         # Contains the core logic for processing a single file.
├── validator.py              # Contains all validation logic (for files and lines).
├── utils.py                  # Utility functions, e.g., for logging setup.
├── api.py                    # FastAPI application for exposing endpoints.
├── requirements.txt          # Python dependencies.
├── test_bulk.py              # Script for generating test files and triggering bulk processing.
└── README.md                 # Project documentation.
```
