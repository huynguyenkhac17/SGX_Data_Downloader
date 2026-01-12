# SGX Derivatives Data Downloader

## Features

- Download data automatically every day. 
- Recovering corrupted files
- Detailed and flexible logging 
- Command line interface  
- YAML configuration 
- Scheduler daemon mode  

## Quickly Setup

```bash
# Dependencies
pip install -r requirements.txt

# Download files today
python -m src.main --today

# Daemon mode
python -m src.main --daemon

# Help
python -m src.main --help
```

## Downloaded Files

1. **WEBPXTICK_DT-YYYYMMDD.zip** - Tick ​​data 
2. **TickData_structure.dat** - Tick ​​data structure
3. **TC_YYYYMMDD.txt** - File Trade Cancellation  
4. **TC_structure.dat** - TC data structure

# Project Structure

```
sgx_downloader/
├── src/                          # Source code package
│   ├── __init__.py              # Package marker
│   ├── __main__.py              # Module entry point (python -m src)
│   ├── main.py                  # Application entry point
│   ├── config/                  # Configuration management
│   │   ├── __init__.py
│   │   └── config_loader.py     # Loads and manages configuration
│   ├── core/                    # Core business logic
│   │   ├── __init__.py
│   │   ├── downloader.py        # SGX data downloader
│   │   ├── scheduler.py         # Task scheduling
│   │   └── recovery.py          # Error recovery & retry logic
│   ├── utils/                   # Utility modules
│   │   ├── __init__.py
│   │   ├── date_utils.py        # Date utilities
│   │   ├── file_utils.py        # File utilities
│   │   └── logger.py            # Logging configuration
│   └── data/                    # Data management
│       ├── __init__.py
│       └── index_manager.py     # Data indexing
├── config/                      # Configuration files
│   ├── default.yaml             # Default configuration
│   └── logging.yaml             # Logging configuration
├── data/                        # Data storage directory
│   └── .gitkeep
├── logs/                        # Log files directory
│   └── .gitkeep
├── run.py                       # Root entry point script
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── STRUCTURE.md                 # This file
└── .git/                        # Git repository
```

## How to Run

```bash
python run.py --today
```


## Available Commands

```
python run.py [OPTIONS]

Options:
  -c, --config TEXT       Path to YAML configuration file
  -d, --date TEXT         Download files for specific date (YYYY-MM-DD)
  --start-date TEXT       Start date (YYYY-MM-DD)
  --end-date TEXT         End date (YYYY-MM-DD)
  --today                 Download today's files
  --daemon                Run in daemon mode (daily)
  --retry-failed          Retry failed downloads
  --rebuild-index         Rebuild index table
  -v, --verbose           Verbose logging
  --help                  Show this message and exit
```

## Examples

```bash
# Download today's files
python run.py --today

# Download specific date
python run.py --date 2024-01-12

# Download date range
python run.py --start-date 2024-01-01 --end-date 2024-01-31

# Run in daemon mode
python run.py --daemon

# Retry failed downloads
python run.py --retry-failed

# Verbose output
python run.py --today --verbose

# Custom config
python run.py --config /path/to/custom.yaml --today
```


## Configuration

Edit `config/default.yaml` for configuration settings like:
- SGX base URL
- Download directory
- Max retries
- Timeout settings
- Logging level


## License

Dự án demo được xây dựng lại. Không bao gồm mã nguồn hay tài sản nội bộ/proprietary.
