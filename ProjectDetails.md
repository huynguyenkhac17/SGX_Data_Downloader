# SGX Derivatives Data Downloader

## Project Overview

### Objective
Design a Python tool to automatically download derivative data files daily from the Singapore Exchange (SGX) at:
https://www.sgx.com/research-education/derivatives

### Files to download
1. **WEBPXTICK_DT-*.zip** - Real-time tick data
2. **TickData_structure.dat** - Tick ​​data structure
3. **TC_*.txt** - Trade Cancellation File
4. **TC_structure.dat** - Transaction cancellation data structure

## Technical analysis

### Analysised URL Pattern
Based on research of existing projects, SGX uses the following pattern:
```
https://links.sgx.com/1.0.0/derivatives-historical/{url_id}/{file_type}
```

### Index Table Mechanism
- SGX uses URL IDs to map to dates
- Need to maintain an index table to map the date → URL ID
- URL ID from 2755 (ngày 2013-04-05)

### Data delivery time
- Data is provided on the next business day after 2:00 PM SGT
- Data is only available for the last 5 trading days (Time & Sales)
- Settlement data is stored for 60 trading days

## Project structure

### Folder Structure
```
sgx_downloader/
├── src/
│   ├── __init__.py
│   ├── main.py              # main Entry point
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py      # Default configuration
│   │   └── config_loader.py # Read configuration file
│   ├── core/
│   │   ├── __init__.py
│   │   ├── downloader.py    # Logic tải file
│   │   ├── scheduler.py     # Lập lịch tự động
│   │   └── recovery.py      # Phục hồi file bị lỗi
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── logger.py        # Logging configuration
│   │   ├── date_utils.py    # Date processing
│   │   └── file_utils.py    # File utility
│   └── data/
│       ├── __init__.py
│       ├── index_manager.py # Table index management
│       └── url_builder.py   # URL builder
├── config/
│   ├── default.yaml         # Default configuration
│   └── logging.yaml         # logging configuration
├── data/
│   ├── downloads/           # download folder
│   ├── index/              # index table storage
│   └── recovery/           # recovery file
├── logs/                   # File log
├── requirements.txt        # Dependencies
└── README.md
```

### Dependencies chính
```python
requests>=2.31.0
pyyaml>=6.0
schedule>=1.2.0
click>=8.1.0
pandas>=2.0.0
beautifulsoup4>=4.12.0
```

## Module design details

### 1. Main Entry Point (main.py)
Application's starting point, is the command-line interface (CLI) processing

### 2. Downloader Core (downloader.py)
Implement the logic for downloading the main file from SGX

### 3. Index Manager (index_manager.py)
Manage index tables that map dates to URL IDs

### 4. Recovery Manager (recovery.py)
Manage and recover failed downloads

### 5. Scheduler (scheduler.py)
Automate scheduled file downloads

### 6. Configuration Loader (config_loader.py)
Application configuration management

## Logging Configuration

### Logging Configuration (logging.yaml)
Centralized logging management for the entire application

### Application Configuration (default.yaml)
```yaml
# SGX Downloader Configuration
sgx:
  base_url: "https://links.sgx.com/1.0.0/derivatives-historical"
  max_retries: 3
  retry_delay: 5  # seconds
  timeout: 30     # seconds
  chunk_size: 8192

files:
  types:
    - "WEBPXTICK_DT"
    - "TickData_structure.dat"
    - "TC"
    - "TC_structure.dat"
  download_path: "data/downloads"
  
schedule:
  daily_time: "15:30"  # SGT
  timezone: "Asia/Singapore"
  
recovery:
  max_retry_attempts: 5
  retry_interval_hours: 2
  cleanup_days: 30

logging:
  level: "INFO"
  file_path: "logs/sgx_downloader.log"
```



